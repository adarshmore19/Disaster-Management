"""Operator-assisted LGD reconciliation persistence, review decisions, and report exports."""

from __future__ import annotations

import csv
import io
import uuid
from datetime import UTC, datetime
from typing import Any

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, load_only

from app.models.geography import LgdReconciliationDecision, LgdReconciliationRun, Locality
from app.modules.geography.reconciliation import (
    LgdCsvValidationError,
    LgdVillageRecord,
    SourceVillageRecord,
    parse_lgd_csv,
    reconcile_villages,
)


def _load_source_villages_from_db(
    session: Session,
) -> tuple[list[Locality], list[SourceVillageRecord]]:
    localities = list(
        session.scalars(
            select(Locality)
            .options(
                load_only(
                    Locality.id,
                    Locality.source_record_id,
                    Locality.name,
                    Locality.locality_type,
                    Locality.census_2011_code,
                    Locality.sub_district_name,
                    Locality.lgd_code,
                    Locality.reconciliation_status,
                )
            )
            .order_by(Locality.id)
        ).all()
    )
    source_records = [
        SourceVillageRecord(
            source_record_id=loc.source_record_id,
            name=loc.name,
            census_2011_code=loc.census_2011_code,
            sub_district_code=None,
            sub_district_name=loc.sub_district_name,
        )
        for loc in localities
    ]
    return localities, source_records


def run_lgd_reconciliation(
    session: Session,
    *,
    csv_content: bytes | str | None = None,
    file_name: str | None = None,
    created_by: str = "operator",
    expected_district: str = "Chandrapur",
    apply_exact_matches: bool = False,
) -> LgdReconciliationRun:
    """Execute pending or CSV-backed LGD reconciliation and persist candidate decisions."""
    localities, source_records = _load_source_villages_from_db(session)
    if not localities:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No Chandrapur locality polygons found in database.",
        )

    lgd_records: list[LgdVillageRecord] | None = None
    checksum: str | None = None
    warnings: list[str] = []

    if csv_content is not None:
        try:
            lgd_records, checksum, warnings = parse_lgd_csv(
                csv_content, expected_district=expected_district
            )
        except LgdCsvValidationError as exc:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail=str(exc),
            ) from exc

    outcomes, report = reconcile_villages(source_records, lgd_rows=lgd_records)
    report_dict = report.to_dict()
    report_dict["csv_warnings"] = warnings
    report_dict["unnamed_polygons_count"] = sum(
        1
        for loc in localities
        if loc.locality_type == "unassigned_polygon" or "unnamed polygon" in loc.name.lower()
    )

    run = LgdReconciliationRun(
        id=uuid.uuid4(),
        lgd_reference_status=report.lgd_reference_status,
        lgd_file_name=file_name,
        lgd_file_checksum=checksum,
        total_localities=len(localities),
        lgd_total_rows=report.lgd_total_rows,
        exact_matches=report.exact_matches_count,
        probable_matches=report.probable_matches_count,
        ambiguous_matches=report.ambiguous_matches_count,
        unmatched_localities=report.unmatched_datameet_count,
        unmatched_lgd=len(report.unmatched_lgd_records),
        report_json=report_dict,
        created_by=created_by,
    )
    session.add(run)
    session.flush()

    used_existing_lgd: dict[str, int] = {
        loc.lgd_code: loc.id for loc in localities if loc.lgd_code
    }

    for loc in localities:
        outcome = outcomes[loc.source_record_id]
        primary_cand = outcome.candidates[0] if outcome.candidates else None
        decision_status = "pending_review"
        decided_by: str | None = None
        decided_at: datetime | None = None
        note: str | None = None

        if outcome.candidates and len(outcome.candidates) > 1:
            note = "Candidates: " + ", ".join(
                f"{c.lgd_code} ({c.village_name})" for c in outcome.candidates
            )

        if (
            apply_exact_matches
            and outcome.match_category == "exact"
            and outcome.lgd_code is not None
        ):
            conflict_loc_id = used_existing_lgd.get(outcome.lgd_code)
            if conflict_loc_id is None or conflict_loc_id == loc.id:
                loc.lgd_code = outcome.lgd_code
                loc.reconciliation_status = "operator_confirmed_lgd"
                used_existing_lgd[outcome.lgd_code] = loc.id
                decision_status = "confirmed"
                decided_by = created_by
                decided_at = datetime.now(UTC)
                note = f"Auto-applied exact rule {outcome.matching_rule} with geometry preserved."
        elif lgd_records is not None and loc.lgd_code is None:
            # Record non-merging intermediate status without touching existing geometry or names.
            loc.reconciliation_status = outcome.reconciliation_status

        decision = LgdReconciliationDecision(
            run_id=run.id,
            locality_id=loc.id,
            match_category=outcome.match_category,
            candidate_lgd_code=primary_cand.lgd_code if primary_cand else None,
            candidate_village_name=primary_cand.village_name if primary_cand else None,
            candidate_sub_district=primary_cand.sub_district_name if primary_cand else None,
            matching_rule=outcome.matching_rule,
            decision_status=decision_status,
            decided_by=decided_by,
            decided_at=decided_at,
            decision_note=note,
        )
        session.add(decision)

    session.commit()
    session.refresh(run)
    return run


def record_manual_decision(
    session: Session,
    *,
    decision_id: int,
    action: str,
    decided_by: str,
    lgd_code: str | None = None,
    note: str | None = None,
) -> tuple[LgdReconciliationDecision, Locality]:
    """Confirm or reject an LGD reconciliation decision without merging or altering geometry."""
    decision = session.get(LgdReconciliationDecision, decision_id)
    if decision is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Reconciliation decision {decision_id} was not found.",
        )

    locality = session.get(Locality, decision.locality_id)
    if locality is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Locality {decision.locality_id} was not found.",
        )

    now = datetime.now(UTC)
    if action == "confirm":
        chosen_lgd = (lgd_code or decision.candidate_lgd_code or "").strip()
        if not chosen_lgd:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="Confirmation requires a candidate or operator-supplied LGD code.",
            )
        existing_holder = session.scalar(
            select(Locality).where(Locality.lgd_code == chosen_lgd, Locality.id != locality.id)
        )
        if existing_holder is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    f"LGD code {chosen_lgd} is already assigned to locality id={existing_holder.id}"
                    f" ({existing_holder.name}). Resolve conflict manually; never merge silently."
                ),
            )
        locality.lgd_code = chosen_lgd
        locality.reconciliation_status = "operator_confirmed_lgd"
        decision.candidate_lgd_code = chosen_lgd
        decision.decision_status = "confirmed"
    elif action == "reject":
        locality.lgd_code = None
        locality.reconciliation_status = "operator_rejected_lgd"
        decision.decision_status = "rejected"
    else:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Invalid action. Expected 'confirm' or 'reject'.",
        )

    decision.decided_by = decided_by
    decision.decided_at = now
    if note:
        decision.decision_note = note
    session.commit()
    session.refresh(decision)
    session.refresh(locality)
    return decision, locality


def get_latest_reconciliation_run(session: Session) -> LgdReconciliationRun | None:
    """Fetch the most recent reconciliation run if one exists."""
    return session.scalar(
        select(LgdReconciliationRun).order_by(LgdReconciliationRun.created_at.desc()).limit(1)
    )


def build_reconciliation_summary(session: Session) -> dict[str, Any]:
    """Return authoritative live database counts + latest LGD run status."""
    locality_rows = session.execute(
        select(
            Locality.locality_type,
            Locality.name,
            Locality.lgd_code,
            Locality.reconciliation_status,
            Locality.is_duplicate_name_in_taluka,
        )
    ).all()
    latest_run = get_latest_reconciliation_run(session)

    total_localities = len(locality_rows)
    unnamed_count = sum(
        1
        for loc in locality_rows
        if loc.locality_type == "unassigned_polygon" or "unnamed polygon" in loc.name.lower()
    )
    confirmed_lgd_count = sum(1 for loc in locality_rows if loc.lgd_code is not None)
    dup_census_count = sum(
        1 for loc in locality_rows if loc.reconciliation_status == "duplicate_census_code"
    )
    dup_name_count = sum(1 for loc in locality_rows if loc.is_duplicate_name_in_taluka)

    if latest_run is not None:
        decision_statuses = list(
            session.scalars(
                select(LgdReconciliationDecision.decision_status).where(
                    LgdReconciliationDecision.run_id == latest_run.id
                )
            ).all()
        )
        pending_review_count = sum(1 for s in decision_statuses if s == "pending_review")
        confirmed_decisions_count = sum(1 for s in decision_statuses if s == "confirmed")
        rejected_decisions_count = sum(1 for s in decision_statuses if s == "rejected")
    else:
        pending_review_count = total_localities - confirmed_lgd_count
        confirmed_decisions_count = 0
        rejected_decisions_count = 0

    return {
        "latest_run_id": str(latest_run.id) if latest_run else None,
        "lgd_reference_status": (
            latest_run.lgd_reference_status
            if latest_run
            else "BLOCKED_CAPTCHA_MANUAL_EXPORT_REQUIRED"
        ),
        "lgd_file_name": latest_run.lgd_file_name if latest_run else None,
        "lgd_file_checksum": latest_run.lgd_file_checksum if latest_run else None,
        "last_run_at": latest_run.created_at.isoformat() if latest_run else None,
        "total_locality_polygons": total_localities,
        "unnamed_polygons_count": unnamed_count,
        "confirmed_lgd_count": confirmed_lgd_count,
        "unreconciled_count": total_localities - confirmed_lgd_count,
        "duplicate_census_code_count": dup_census_count,
        "duplicate_name_in_taluka_count": dup_name_count,
        "exact_matches": latest_run.exact_matches if latest_run else 0,
        "probable_matches": latest_run.probable_matches if latest_run else 0,
        "ambiguous_matches": latest_run.ambiguous_matches if latest_run else 0,
        "unmatched_localities": (
            latest_run.unmatched_localities if latest_run else total_localities
        ),
        "unmatched_lgd": latest_run.unmatched_lgd if latest_run else 0,
        "pending_review_count": pending_review_count,
        "confirmed_decisions_count": confirmed_decisions_count,
        "rejected_decisions_count": rejected_decisions_count,
    }


def export_reconciliation_csv(session: Session) -> str:
    """Export per-locality reconciliation status and latest operator decisions as CSV."""
    latest_run = get_latest_reconciliation_run(session)
    localities = session.execute(
        select(
            Locality.id,
            Locality.source_record_id,
            Locality.name,
            Locality.sub_district_name,
            Locality.census_2011_code,
            Locality.lgd_code,
            Locality.reconciliation_status,
            Locality.is_duplicate_name_in_taluka,
        ).order_by(Locality.id)
    ).all()

    decisions_by_loc: dict[int, LgdReconciliationDecision] = {}
    if latest_run is not None:
        rows = session.scalars(
            select(LgdReconciliationDecision).where(
                LgdReconciliationDecision.run_id == latest_run.id
            )
        ).all()
        decisions_by_loc = {row.locality_id: row for row in rows}

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        [
            "locality_id",
            "source_record_id",
            "name",
            "sub_district_name",
            "census_2011_code",
            "assigned_lgd_code",
            "reconciliation_status",
            "is_duplicate_name_in_taluka",
            "match_category",
            "matching_rule",
            "candidate_lgd_code",
            "candidate_village_name",
            "decision_status",
            "decided_by",
            "decided_at",
            "decision_note",
        ]
    )
    for loc in localities:
        dec = decisions_by_loc.get(loc.id)
        writer.writerow(
            [
                loc.id,
                loc.source_record_id,
                loc.name,
                loc.sub_district_name or "",
                loc.census_2011_code or "",
                loc.lgd_code or "",
                loc.reconciliation_status,
                loc.is_duplicate_name_in_taluka,
                dec.match_category if dec else "unmatched",
                dec.matching_rule if dec else "lgd_reference_unavailable",
                dec.candidate_lgd_code if dec and dec.candidate_lgd_code else "",
                dec.candidate_village_name if dec and dec.candidate_village_name else "",
                dec.decision_status if dec else "pending_review",
                dec.decided_by if dec and dec.decided_by else "",
                dec.decided_at.isoformat() if dec and dec.decided_at else "",
                dec.decision_note if dec and dec.decision_note else "",
            ]
        )
    return buf.getvalue()
