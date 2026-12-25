"""Administrative reconciliation between DataMeet boundaries and LGD references."""

from __future__ import annotations

import csv
import hashlib
import io
import re
from collections import Counter, defaultdict
from dataclasses import asdict, dataclass
from typing import Any


class LgdCsvValidationError(ValueError):
    """Raised when an uploaded LGD village CSV fails schema or content validation."""


def normalize_admin_name(name: str | None) -> str:
    """Normalize village/sub-district names conservatively without phonetic guessing."""
    if not name:
        return ""
    cleaned = re.sub(r"\s+", " ", name.strip().lower())
    cleaned = re.sub(r"[^a-z0-9\s]", "", cleaned)
    return cleaned.strip()


def strip_census_urban_suffix(name: str | None) -> str:
    """Strip Census bracket suffixes like '(CT)' or '(M Cl)' for probable matching."""
    if not name:
        return ""
    without_parens = re.sub(r"\([^)]*\)", " ", name)
    return normalize_admin_name(without_parens)


_HEADER_ALIASES: dict[str, tuple[str, ...]] = {
    "lgd_code": (
        "lgd_code",
        "village code",
        "village_code",
        "village lgd code",
        "village_lgd_code",
        "lgd village code",
    ),
    "village_name": (
        "village_name",
        "village name",
        "village name (in english)",
        "village name(in english)",
        "village_name_en",
        "name",
    ),
    "census_2011_code": (
        "census_2011_code",
        "census 2011 code",
        "census_code",
        "census code",
        "census2011code",
        "village code(incensus)",
        "village code (in census)",
    ),
    "sub_district_name": (
        "sub_district_name",
        "sub-district name",
        "sub-district name (in english)",
        "subdistrict name",
        "taluka",
        "tehsil",
        "block",
    ),
    "district_name": (
        "district_name",
        "district name",
        "district name (in english)",
        "district",
    ),
}


def _normalize_header(col: str) -> str:
    return re.sub(r"\s+", " ", col.strip().lower())


def parse_lgd_csv(
    raw_content: bytes | str,
    *,
    expected_district: str = "Chandrapur",
) -> tuple[list[LgdVillageRecord], str, list[str]]:
    """Validate and parse an officially downloaded LGD village CSV without inventing fields."""
    raw_bytes = raw_content if isinstance(raw_content, bytes) else raw_content.encode("utf-8")
    if not raw_bytes.strip():
        raise LgdCsvValidationError("Uploaded LGD CSV file is empty.")

    checksum = hashlib.sha256(raw_bytes).hexdigest()
    try:
        text = raw_bytes.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise LgdCsvValidationError("LGD CSV must be UTF-8 encoded.") from exc

    reader = csv.DictReader(io.StringIO(text))
    if not reader.fieldnames:
        raise LgdCsvValidationError("LGD CSV is missing a header row.")

    normalized_headers = {_normalize_header(h): h for h in reader.fieldnames if h}
    col_map: dict[str, str] = {}
    for canonical, aliases in _HEADER_ALIASES.items():
        for alias in aliases:
            if alias in normalized_headers:
                col_map[canonical] = normalized_headers[alias]
                break

    missing_required = [c for c in ("lgd_code", "village_name") if c not in col_map]
    if missing_required:
        raise LgdCsvValidationError(
            "LGD CSV is missing required columns: "
            + ", ".join(missing_required)
            + ". Expected headers such as 'Village Code' / 'lgd_code' and "
            "'Village Name (In English)' / 'village_name'."
        )

    records: list[LgdVillageRecord] = []
    warnings: list[str] = []
    seen_lgd_codes: set[str] = set()
    non_matching_districts: set[str] = set()

    for idx, row in enumerate(reader, start=2):
        lgd_code = (row.get(col_map["lgd_code"]) or "").strip()
        village_name = (row.get(col_map["village_name"]) or "").strip()
        census_code = (
            (row.get(col_map["census_2011_code"]) or "").strip()
            if "census_2011_code" in col_map
            else None
        ) or None
        sub_district_name = (
            (row.get(col_map["sub_district_name"]) or "").strip()
            if "sub_district_name" in col_map
            else None
        ) or None
        district_val = (
            (row.get(col_map["district_name"]) or "").strip()
            if "district_name" in col_map
            else None
        ) or None

        if not lgd_code or not re.fullmatch(r"\d{3,12}", lgd_code):
            raise LgdCsvValidationError(
                f"Row {idx} has invalid or missing numeric LGD code: {lgd_code!r}."
            )
        if not village_name:
            raise LgdCsvValidationError(f"Row {idx} has empty village_name for LGD {lgd_code}.")
        if lgd_code in seen_lgd_codes:
            raise LgdCsvValidationError(f"Duplicate LGD code {lgd_code} found at row {idx}.")
        seen_lgd_codes.add(lgd_code)

        if (
            district_val
            and expected_district
            and normalize_admin_name(district_val) != normalize_admin_name(expected_district)
        ):
            non_matching_districts.add(district_val)

        records.append(
            LgdVillageRecord(
                lgd_code=lgd_code,
                village_name=village_name,
                census_2011_code=census_code,
                sub_district_name=sub_district_name,
            )
        )

    if not records:
        raise LgdCsvValidationError("LGD CSV contains headers but zero village rows.")

    if non_matching_districts:
        raise LgdCsvValidationError(
            "LGD CSV contains rows outside expected district "
            f"{expected_district!r}: {sorted(non_matching_districts)}."
        )

    if "census_2011_code" not in col_map:
        warnings.append(
            "CSV omitted census_2011_code; matching relies on sub-district and village names."
        )
    if "sub_district_name" not in col_map:
        warnings.append(
            "CSV omitted sub_district_name; cross-taluka collisions will be marked ambiguous."
        )

    return records, checksum, warnings


@dataclass(frozen=True)
class SourceVillageRecord:
    """Minimal record extracted from DataMeet CSV/GeoJSON for reconciliation."""

    source_record_id: str
    name: str
    census_2011_code: str | None
    sub_district_code: str | None
    sub_district_name: str | None


@dataclass(frozen=True)
class LgdVillageRecord:
    """Official Local Government Directory village reference record."""

    lgd_code: str
    village_name: str
    census_2011_code: str | None
    sub_district_name: str | None


@dataclass(frozen=True)
class VillageReconciliationOutcome:
    """Per-village reconciliation result with explicit category and provenance rule."""

    source_record_id: str
    reconciliation_status: str
    lgd_code: str | None
    is_duplicate_name_in_taluka: bool
    match_category: str = "unmatched"
    matching_rule: str = "unmatched"
    candidates: tuple[LgdVillageRecord, ...] = ()


@dataclass(frozen=True)
class ReconciliationReport:
    """Summary report audited and persisted during Chandrapur boundary ingestion."""

    lgd_reference_status: str
    datameet_total_rows: int
    datameet_with_valid_geometry: int
    datameet_missing_geometry: int
    datameet_invalid_rejected: int
    datameet_repaired_geometries: int
    datameet_duplicate_census_codes: list[str]
    datameet_duplicate_name_taluka_pairs: list[dict[str, Any]]
    lgd_total_rows: int | None
    matched_by_census_code: int
    matched_by_exact_name_taluka: int
    ambiguous_name_matches: list[dict[str, Any]]
    unmatched_datameet_records: list[dict[str, Any]]
    unmatched_lgd_records: list[dict[str, Any]]
    exact_matches_count: int = 0
    probable_matches_count: int = 0
    ambiguous_matches_count: int = 0
    unmatched_datameet_count: int = 0
    probable_matches: list[dict[str, Any]] | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def reconcile_villages(
    datameet_rows: list[SourceVillageRecord],
    lgd_rows: list[LgdVillageRecord] | None = None,
    *,
    with_valid_geometry_count: int | None = None,
    missing_geometry_count: int = 0,
    invalid_rejected_count: int = 0,
    repaired_geometry_count: int = 0,
) -> tuple[dict[str, VillageReconciliationOutcome], ReconciliationReport]:
    """Reconcile DataMeet records against optional LGD rows without silent merging."""
    census_counts = Counter(
        r.census_2011_code for r in datameet_rows if r.census_2011_code
    )
    dup_census = sorted(code for code, count in census_counts.items() if count > 1)

    pair_groups: dict[tuple[str, str], list[SourceVillageRecord]] = defaultdict(list)
    for row in datameet_rows:
        taluka_key = row.sub_district_code or normalize_admin_name(row.sub_district_name)
        name_key = normalize_admin_name(row.name)
        pair_groups[(taluka_key, name_key)].append(row)

    dup_name_pairs: list[dict[str, Any]] = []
    dup_source_ids: set[str] = set()
    for (taluka_key, name_key), group in sorted(pair_groups.items()):
        if name_key and len(group) > 1:
            for item in group:
                dup_source_ids.add(item.source_record_id)
            dup_name_pairs.append(
                {
                    "taluka_key": taluka_key,
                    "normalized_name": name_key,
                    "count": len(group),
                    "source_record_ids": [g.source_record_id for g in group],
                }
            )

    outcomes: dict[str, VillageReconciliationOutcome] = {}

    if lgd_rows is None:
        unmatched_dm_pending: list[dict[str, Any]] = []
        for row in datameet_rows:
            lowered = row.name.strip().lower()
            is_unnamed = (
                lowered.startswith("unnamed")
                or lowered.startswith("[unnamed")
                or not normalize_admin_name(row.name)
            )
            if row.census_2011_code in dup_census:
                status = "duplicate_census_code"
                rule = "duplicate_census_code_in_datameet"
            else:
                status = "unreconciled_no_lgd"
                rule = "unnamed_polygon" if is_unnamed else "lgd_reference_unavailable"
            outcomes[row.source_record_id] = VillageReconciliationOutcome(
                source_record_id=row.source_record_id,
                reconciliation_status=status,
                lgd_code=None,
                is_duplicate_name_in_taluka=row.source_record_id in dup_source_ids,
                match_category="unmatched",
                matching_rule=rule,
            )
            if is_unnamed or row.census_2011_code in dup_census:
                unmatched_dm_pending.append(
                    {
                        "source_record_id": row.source_record_id,
                        "name": row.name,
                        "reason": rule,
                    }
                )

        report = ReconciliationReport(
            lgd_reference_status="BLOCKED_CAPTCHA_MANUAL_EXPORT_REQUIRED",
            datameet_total_rows=len(datameet_rows),
            datameet_with_valid_geometry=(
                with_valid_geometry_count
                if with_valid_geometry_count is not None
                else len(datameet_rows)
            ),
            datameet_missing_geometry=missing_geometry_count,
            datameet_invalid_rejected=invalid_rejected_count,
            datameet_repaired_geometries=repaired_geometry_count,
            datameet_duplicate_census_codes=dup_census,
            datameet_duplicate_name_taluka_pairs=dup_name_pairs,
            lgd_total_rows=None,
            matched_by_census_code=0,
            matched_by_exact_name_taluka=0,
            ambiguous_name_matches=[],
            unmatched_datameet_records=unmatched_dm_pending,
            unmatched_lgd_records=[],
            exact_matches_count=0,
            probable_matches_count=0,
            ambiguous_matches_count=0,
            unmatched_datameet_count=len(datameet_rows),
            probable_matches=[],
        )
        return outcomes, report

    # Build strict LGD lookup tables.
    lgd_by_census: dict[str, list[LgdVillageRecord]] = defaultdict(list)
    lgd_by_pair: dict[tuple[str, str], list[LgdVillageRecord]] = defaultdict(list)
    lgd_by_stripped_pair: dict[tuple[str, str], list[LgdVillageRecord]] = defaultdict(list)
    lgd_by_name: dict[str, list[LgdVillageRecord]] = defaultdict(list)
    for lgd in lgd_rows:
        if lgd.census_2011_code:
            lgd_by_census[lgd.census_2011_code].append(lgd)
        sub_norm = normalize_admin_name(lgd.sub_district_name)
        name_norm = normalize_admin_name(lgd.village_name)
        stripped_norm = strip_census_urban_suffix(lgd.village_name)
        lgd_by_pair[(sub_norm, name_norm)].append(lgd)
        lgd_by_stripped_pair[(sub_norm, stripped_norm)].append(lgd)
        if stripped_norm:
            lgd_by_name[stripped_norm].append(lgd)

    matched_census_count = 0
    matched_name_count = 0
    probable_matches_list: list[dict[str, Any]] = []
    used_lgd_codes: set[str] = set()
    ambiguous_matches: list[dict[str, Any]] = []
    unmatched_dm: list[dict[str, Any]] = []

    for row in datameet_rows:
        is_dup_name = row.source_record_id in dup_source_ids
        lowered = row.name.strip().lower()
        is_unnamed = (
            lowered.startswith("unnamed")
            or lowered.startswith("[unnamed")
            or not normalize_admin_name(row.name)
        )
        if row.census_2011_code and row.census_2011_code in dup_census:
            cands = tuple(lgd_by_census.get(row.census_2011_code, ()))
            outcomes[row.source_record_id] = VillageReconciliationOutcome(
                source_record_id=row.source_record_id,
                reconciliation_status="duplicate_census_code",
                lgd_code=None,
                is_duplicate_name_in_taluka=is_dup_name,
                match_category="ambiguous" if cands else "unmatched",
                matching_rule="duplicate_census_code_in_datameet",
                candidates=cands,
            )
            unmatched_dm.append(
                {
                    "source_record_id": row.source_record_id,
                    "name": row.name,
                    "reason": "duplicate_census_code_in_datameet",
                }
            )
            continue

        # 1. EXACT: Unique Census 2011 code match.
        if row.census_2011_code and row.census_2011_code in lgd_by_census:
            candidates = lgd_by_census[row.census_2011_code]
            if len(candidates) == 1:
                lgd_match = candidates[0]
                used_lgd_codes.add(lgd_match.lgd_code)
                matched_census_count += 1
                outcomes[row.source_record_id] = VillageReconciliationOutcome(
                    source_record_id=row.source_record_id,
                    reconciliation_status="matched_lgd",
                    lgd_code=lgd_match.lgd_code,
                    is_duplicate_name_in_taluka=is_dup_name,
                    match_category="exact",
                    matching_rule="census_2011_exact",
                    candidates=(lgd_match,),
                )
                continue
            ambiguous_matches.append(
                {
                    "source_record_id": row.source_record_id,
                    "name": row.name,
                    "reason": "multiple_lgd_rows_share_census_2011_code",
                    "candidate_lgd_codes": [c.lgd_code for c in candidates],
                }
            )
            outcomes[row.source_record_id] = VillageReconciliationOutcome(
                source_record_id=row.source_record_id,
                reconciliation_status="ambiguous_name",
                lgd_code=None,
                is_duplicate_name_in_taluka=is_dup_name,
                match_category="ambiguous",
                matching_rule="multiple_lgd_rows_share_census_2011_code",
                candidates=tuple(candidates),
            )
            continue

        # 2. EXACT: Unique normalized (sub_district_name, village_name) match without conflicts.
        sub_norm = normalize_admin_name(row.sub_district_name)
        name_norm = normalize_admin_name(row.name)
        dm_pair = (sub_norm, name_norm)
        pair_candidates = lgd_by_pair.get(dm_pair, [])
        if not is_dup_name and len(pair_candidates) == 1 and sub_norm and name_norm:
            lgd_match = pair_candidates[0]
            census_conflict = bool(
                row.census_2011_code
                and lgd_match.census_2011_code
                and row.census_2011_code != lgd_match.census_2011_code
            )
            if census_conflict:
                probable_matches_list.append(
                    {
                        "source_record_id": row.source_record_id,
                        "name": row.name,
                        "sub_district_name": row.sub_district_name,
                        "candidate_lgd_code": lgd_match.lgd_code,
                        "reason": "name_taluka_match_with_census_mismatch",
                    }
                )
                outcomes[row.source_record_id] = VillageReconciliationOutcome(
                    source_record_id=row.source_record_id,
                    reconciliation_status="probable_match",
                    lgd_code=None,
                    is_duplicate_name_in_taluka=False,
                    match_category="probable",
                    matching_rule="name_taluka_match_census_mismatch",
                    candidates=(lgd_match,),
                )
                continue
            used_lgd_codes.add(lgd_match.lgd_code)
            matched_name_count += 1
            outcomes[row.source_record_id] = VillageReconciliationOutcome(
                source_record_id=row.source_record_id,
                reconciliation_status="matched_lgd",
                lgd_code=lgd_match.lgd_code,
                is_duplicate_name_in_taluka=False,
                match_category="exact",
                matching_rule="exact_name_and_taluka",
                candidates=(lgd_match,),
            )
            continue

        if len(pair_candidates) > 1 or (is_dup_name and len(pair_candidates) >= 1):
            ambiguous_matches.append(
                {
                    "source_record_id": row.source_record_id,
                    "name": row.name,
                    "sub_district_name": row.sub_district_name,
                    "reason": "ambiguous_name_or_duplicate_in_taluka",
                    "candidate_lgd_codes": [c.lgd_code for c in pair_candidates],
                }
            )
            outcomes[row.source_record_id] = VillageReconciliationOutcome(
                source_record_id=row.source_record_id,
                reconciliation_status="ambiguous_name",
                lgd_code=None,
                is_duplicate_name_in_taluka=is_dup_name,
                match_category="ambiguous",
                matching_rule="ambiguous_name_or_duplicate_in_taluka",
                candidates=tuple(pair_candidates),
            )
            continue

        # 3. PROBABLE: Suffix-stripped match inside same taluka, or unique district-wide name match.
        stripped_name = strip_census_urban_suffix(row.name)
        stripped_pair_candidates = (
            lgd_by_stripped_pair.get((sub_norm, stripped_name), [])
            if sub_norm and stripped_name
            else []
        )
        if not is_dup_name and len(stripped_pair_candidates) == 1:
            lgd_match = stripped_pair_candidates[0]
            probable_matches_list.append(
                {
                    "source_record_id": row.source_record_id,
                    "name": row.name,
                    "sub_district_name": row.sub_district_name,
                    "candidate_lgd_code": lgd_match.lgd_code,
                    "reason": "probable_stripped_suffix_in_taluka",
                }
            )
            outcomes[row.source_record_id] = VillageReconciliationOutcome(
                source_record_id=row.source_record_id,
                reconciliation_status="probable_match",
                lgd_code=None,
                is_duplicate_name_in_taluka=False,
                match_category="probable",
                matching_rule="probable_stripped_suffix_in_taluka",
                candidates=(lgd_match,),
            )
            continue

        if len(stripped_pair_candidates) > 1 or (
            is_dup_name and len(stripped_pair_candidates) >= 1
        ):
            ambiguous_matches.append(
                {
                    "source_record_id": row.source_record_id,
                    "name": row.name,
                    "sub_district_name": row.sub_district_name,
                    "reason": "ambiguous_stripped_name_in_taluka",
                    "candidate_lgd_codes": [c.lgd_code for c in stripped_pair_candidates],
                }
            )
            outcomes[row.source_record_id] = VillageReconciliationOutcome(
                source_record_id=row.source_record_id,
                reconciliation_status="ambiguous_name",
                lgd_code=None,
                is_duplicate_name_in_taluka=is_dup_name,
                match_category="ambiguous",
                matching_rule="ambiguous_stripped_name_in_taluka",
                candidates=tuple(stripped_pair_candidates),
            )
            continue

        district_candidates = (
            lgd_by_name.get(stripped_name, [])
            if stripped_name and not is_unnamed
            else []
        )
        if not is_dup_name and len(district_candidates) == 1:
            lgd_match = district_candidates[0]
            probable_matches_list.append(
                {
                    "source_record_id": row.source_record_id,
                    "name": row.name,
                    "sub_district_name": row.sub_district_name,
                    "candidate_lgd_code": lgd_match.lgd_code,
                    "reason": "probable_unique_district_name_subdistrict_diff",
                }
            )
            outcomes[row.source_record_id] = VillageReconciliationOutcome(
                source_record_id=row.source_record_id,
                reconciliation_status="probable_match",
                lgd_code=None,
                is_duplicate_name_in_taluka=False,
                match_category="probable",
                matching_rule="probable_unique_district_name_subdistrict_diff",
                candidates=(lgd_match,),
            )
            continue

        if len(district_candidates) > 1 or (is_dup_name and len(district_candidates) >= 1):
            ambiguous_matches.append(
                {
                    "source_record_id": row.source_record_id,
                    "name": row.name,
                    "sub_district_name": row.sub_district_name,
                    "reason": "ambiguous_cross_taluka_name_collision",
                    "candidate_lgd_codes": [c.lgd_code for c in district_candidates],
                }
            )
            outcomes[row.source_record_id] = VillageReconciliationOutcome(
                source_record_id=row.source_record_id,
                reconciliation_status="ambiguous_name",
                lgd_code=None,
                is_duplicate_name_in_taluka=is_dup_name,
                match_category="ambiguous",
                matching_rule="ambiguous_cross_taluka_name_collision",
                candidates=tuple(district_candidates),
            )
            continue

        # 4. UNMATCHED
        outcomes[row.source_record_id] = VillageReconciliationOutcome(
            source_record_id=row.source_record_id,
            reconciliation_status="unmatched_datameet",
            lgd_code=None,
            is_duplicate_name_in_taluka=is_dup_name,
            match_category="unmatched",
            matching_rule="unnamed_polygon" if is_unnamed else "no_lgd_match",
        )
        unmatched_dm.append(
            {
                "source_record_id": row.source_record_id,
                "name": row.name,
                "census_2011_code": row.census_2011_code,
                "reason": "unnamed_polygon" if is_unnamed else "no_lgd_match",
            }
        )

    unmatched_lgd = [
        {
            "lgd_code": lgd.lgd_code,
            "village_name": lgd.village_name,
            "census_2011_code": lgd.census_2011_code,
            "sub_district_name": lgd.sub_district_name,
        }
        for lgd in lgd_rows
        if lgd.lgd_code not in used_lgd_codes
    ]

    exact_count = sum(1 for o in outcomes.values() if o.match_category == "exact")
    probable_count = sum(1 for o in outcomes.values() if o.match_category == "probable")
    ambiguous_count = sum(1 for o in outcomes.values() if o.match_category == "ambiguous")
    unmatched_count = sum(1 for o in outcomes.values() if o.match_category == "unmatched")

    report = ReconciliationReport(
        lgd_reference_status="RECONCILED_WITH_LOCAL_LGD_EXPORT",
        datameet_total_rows=len(datameet_rows),
        datameet_with_valid_geometry=(
            with_valid_geometry_count
            if with_valid_geometry_count is not None
            else len(datameet_rows)
        ),
        datameet_missing_geometry=missing_geometry_count,
        datameet_invalid_rejected=invalid_rejected_count,
        datameet_repaired_geometries=repaired_geometry_count,
        datameet_duplicate_census_codes=dup_census,
        datameet_duplicate_name_taluka_pairs=dup_name_pairs,
        lgd_total_rows=len(lgd_rows),
        matched_by_census_code=matched_census_count,
        matched_by_exact_name_taluka=matched_name_count,
        ambiguous_name_matches=ambiguous_matches,
        unmatched_datameet_records=unmatched_dm,
        unmatched_lgd_records=unmatched_lgd,
        exact_matches_count=exact_count,
        probable_matches_count=probable_count,
        ambiguous_matches_count=ambiguous_count,
        unmatched_datameet_count=unmatched_count,
        probable_matches=probable_matches_list,
    )
    return outcomes, report

