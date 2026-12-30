"""API endpoints for event-specific flood impact prediction, readiness, and explainability."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.auth import ActorContext, require_operator
from app.db.session import get_db
from app.models.geography import Locality, Taluka
from app.models.hydrometeorology import FloodEvent
from app.models.prediction import EventLocalityPrediction, PredictionModelRun
from app.modules.flood_impact import (
    ALL_FEATURE_COLUMNS,
    DEFAULT_RISK_THRESHOLDS,
    FEATURE_SCHEMA_VERSION,
    MODEL_FAMILIES,
    assess_training_readiness,
    build_event_feature_matrix,
    run_training_and_persist,
    score_event_localities,
)
from app.schemas.geography import PaginationMeta
from app.schemas.prediction import (
    EventDatasetPreviewResponse,
    EventLocalityPredictionItem,
    EventPredictionsResponse,
    PredictionModelRunItem,
    PredictionModelRunListResponse,
    TopDriverItem,
    TrainingReadinessResponse,
    TrainModelRequest,
)

router = APIRouter(prefix="/predictions", tags=["predictions"])


def _serialize_model_run(run: PredictionModelRun) -> PredictionModelRunItem:
    return PredictionModelRunItem(
        id=str(run.id),
        model_name=run.model_name,
        model_family=run.model_family,
        model_version=run.model_version,
        status=run.status,
        dataset_kind=run.dataset_kind,
        split_strategy=run.split_strategy,
        feature_schema_version=run.feature_schema_version,
        has_artifact=run.artifact_ref is not None,
        training_events_count=run.training_events_count,
        training_rows_count=run.training_rows_count,
        positive_labels_count=run.positive_labels_count,
        negative_labels_count=run.negative_labels_count,
        metrics=run.metrics_json,
        feature_importance=run.feature_importance_json,
        risk_thresholds=run.risk_thresholds_json,
        limitations=run.limitations_json,
        trained_by=run.trained_by,
        created_at=run.created_at,
    )


def _serialize_prediction(
    pred: EventLocalityPrediction,
    locality_name: str,
    taluka_name: str | None,
    model_run: PredictionModelRun,
) -> EventLocalityPredictionItem:
    return EventLocalityPredictionItem(
        id=str(pred.id),
        model_run_id=str(pred.model_run_id),
        model_family=model_run.model_family,
        model_version=model_run.model_version,
        flood_event_id=str(pred.flood_event_id),
        locality_id=pred.locality_id,
        locality_name=locality_name,
        taluka_name=taluka_name,
        prediction_timestamp=pred.prediction_timestamp,
        prediction_cutoff_at=pred.prediction_cutoff_at,
        risk_score=pred.risk_score,
        risk_category=pred.risk_category,
        confidence_tier=pred.confidence_tier,
        uncertainty_interval=pred.uncertainty_interval,
        data_freshness=pred.data_freshness_json,
        top_drivers=[TopDriverItem(**d) for d in pred.top_drivers_json],
        missing_data_warnings=pred.missing_data_warnings,
        evidence_references=pred.evidence_references,
        explanation_summary=pred.explanation_summary,
    )


@router.get("/readiness", response_model=TrainingReadinessResponse)
def get_training_readiness(
    db: Annotated[Session, Depends(get_db)],
) -> TrainingReadinessResponse:
    """Return exact empirical ML readiness status and missing data/label blockers."""
    report = assess_training_readiness(db)
    return TrainingReadinessResponse(
        status=report.status,
        can_train_supervised_model=report.can_train_supervised_model,
        feature_schema_version=report.feature_schema_version,
        localities_total=report.localities_total,
        localities_with_static_terrain=report.localities_with_static_terrain,
        localities_with_hand=report.localities_with_hand,
        flood_events_total=report.flood_events_total,
        verified_events_with_dates=report.verified_events_with_dates,
        weather_observations_total=report.weather_observations_total,
        hydrological_observations_total=report.hydrological_observations_total,
        satellite_scenes_total=report.satellite_scenes_total,
        label_counts=report.label_counts,
        minimum_required_events=report.minimum_required_events,
        minimum_required_positive_labels=report.minimum_required_positive_labels,
        minimum_required_negative_labels=report.minimum_required_negative_labels,
        blockers=report.blockers,
        available_capabilities=report.available_capabilities,
    )


@router.get("/runs", response_model=PredictionModelRunListResponse)
def list_prediction_model_runs(
    db: Annotated[Session, Depends(get_db)],
    dataset_kind: str | None = Query(default=None),
) -> PredictionModelRunListResponse:
    """List recorded ML model training runs (read-only metadata & evaluation metrics)."""
    stmt = select(PredictionModelRun).order_by(PredictionModelRun.created_at.desc())
    if dataset_kind is not None:
        stmt = stmt.where(PredictionModelRun.dataset_kind == dataset_kind)
    runs = list(db.scalars(stmt.limit(50)).all())
    return PredictionModelRunListResponse(
        items=[_serialize_model_run(r) for r in runs],
        supported_model_families=list(MODEL_FAMILIES),
    )


@router.post("/runs/train", response_model=PredictionModelRunItem)
def train_prediction_model_endpoint(
    payload: TrainModelRequest,
    db: Annotated[Session, Depends(get_db)],
    actor: Annotated[ActorContext, Depends(require_operator)],
) -> PredictionModelRunItem:
    """Attempt supervised ML training ONLY when verified locality labels satisfy minimums."""
    if payload.model_family not in MODEL_FAMILIES:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=f"model_family must be one of {list(MODEL_FAMILIES)}",
        )
    if payload.split_strategy not in ("temporal_event_holdout", "spatial_taluka_holdout"):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="split_strategy must be 'temporal_event_holdout' or 'spatial_taluka_holdout'",
        )

    readiness = assess_training_readiness(db)
    if not readiness.can_train_supervised_model:
        blocked = PredictionModelRun(
            id=uuid.uuid4(),
            model_name=payload.model_name,
            model_family=payload.model_family,
            model_version="blocked",
            status="blocked_insufficient_labels",
            dataset_kind="real_chandrapur_labels",
            split_strategy=payload.split_strategy,
            feature_schema_version=FEATURE_SCHEMA_VERSION,
            artifact_ref=None,
            training_events_count=readiness.verified_events_with_dates,
            training_rows_count=0,
            positive_labels_count=readiness.label_counts.get("confirmed_affected", 0),
            negative_labels_count=readiness.label_counts.get("confirmed_unaffected", 0),
            metrics_json={},
            feature_importance_json=[],
            risk_thresholds_json=DEFAULT_RISK_THRESHOLDS,
            limitations_json=readiness.blockers,
            trained_by=actor.actor_id,
            created_at=datetime.now(UTC),
        )
        db.add(blocked)
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=(
                "Supervised training blocked: insufficient verified flood data/labels "
                f"({len(readiness.blockers)} blockers; audit_run_id={blocked.id})."
            ),
        )

    events = list(
        db.scalars(select(FloodEvent).where(FloodEvent.start_date.is_not(None))).all()
    )
    all_rows = []
    for ev in events:
        all_rows.extend(build_event_feature_matrix(db, ev.id, only_supervised_labeled=True))

    artifact_dir = Path("data") / "models"
    run_record, _ = run_training_and_persist(
        db,
        all_rows,
        model_name=payload.model_name,
        model_family=payload.model_family,
        split_strategy=payload.split_strategy,
        dataset_kind="real_chandrapur_labels",
        trained_by=actor.actor_id,
        artifact_dir=artifact_dir,
    )
    return _serialize_model_run(run_record)


@router.get("/dataset/{event_id}", response_model=EventDatasetPreviewResponse)
def get_event_dataset_preview(
    event_id: uuid.UUID,
    db: Annotated[Session, Depends(get_db)],
) -> EventDatasetPreviewResponse:
    """Inspect leakage-checked feature coverage and label status for a flood event."""
    event = db.scalar(select(FloodEvent).where(FloodEvent.id == event_id))
    if event is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Flood event not found.")
    cutoff = event.start_date or event.end_date or datetime.now(UTC)
    rows = build_event_feature_matrix(db, event.id, prediction_cutoff_at=cutoff)
    lbl_counts: dict[str, int] = {
        "confirmed_affected": 0,
        "confirmed_unaffected": 0,
        "unverified": 0,
        "unknown": 0,
        "unlabeled": 0,
    }
    missing_hydromet = 0
    for r in rows:
        key = r.label_status if r.label_status in lbl_counts else "unlabeled"
        lbl_counts[key] += 1
        if r.features.get("rain_48h_mm") is None or r.features.get("river_level_latest_m") is None:
            missing_hydromet += 1

    warning = (
        f"{missing_hydromet}/{len(rows)} localities lack pre-cutoff rainfall or river gauge inputs."
        if missing_hydromet > 0
        else None
    )
    return EventDatasetPreviewResponse(
        flood_event_id=str(event.id),
        event_name=event.event_name,
        prediction_cutoff_at=cutoff,
        feature_schema_version=FEATURE_SCHEMA_VERSION,
        localities_evaluated=len(rows),
        label_counts=lbl_counts,
        feature_columns=list(ALL_FEATURE_COLUMNS),
        missing_hydromet_warning=warning,
    )


@router.get("/events/{event_id}", response_model=EventPredictionsResponse)
def get_event_predictions(
    event_id: uuid.UUID,
    db: Annotated[Session, Depends(get_db)],
    model_run_id: Annotated[uuid.UUID | None, Query()] = None,
    risk_category: Annotated[str | None, Query()] = None,
    taluka_id: Annotated[int | None, Query()] = None,
    limit: Annotated[int, Query(ge=1, le=500)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> EventPredictionsResponse:
    """List calibrated event-specific predictions for localities (never fabricates predictions)."""
    event = db.scalar(select(FloodEvent).where(FloodEvent.id == event_id))
    if event is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Flood event not found.")

    readiness = assess_training_readiness(db)

    if model_run_id is not None:
        model_run = db.scalar(
            select(PredictionModelRun).where(PredictionModelRun.id == model_run_id)
        )
    else:
        model_run = db.scalar(
            select(PredictionModelRun)
            .where(
                PredictionModelRun.status == "completed",
                PredictionModelRun.dataset_kind == "real_chandrapur_labels",
            )
            .order_by(PredictionModelRun.created_at.desc())
            .limit(1)
        )

    base_dist = {"low": 0, "moderate": 0, "high": 0, "critical": 0}
    if model_run is None:
        return EventPredictionsResponse(
            flood_event_id=str(event.id),
            event_name=event.event_name,
            model_run=None,
            risk_distribution=base_dist,
            readiness_status=readiness.status,
            blockers=readiness.blockers,
            items=[],
            pagination=PaginationMeta(total=0, limit=limit, offset=offset),
        )

    # Risk band counts across entire event for selected model run.
    band_rows = db.execute(
        select(
            EventLocalityPrediction.risk_category,
            func.count(EventLocalityPrediction.id),
        )
        .where(
            EventLocalityPrediction.flood_event_id == event_id,
            EventLocalityPrediction.model_run_id == model_run.id,
        )
        .group_by(EventLocalityPrediction.risk_category)
    ).all()
    for band, cnt in band_rows:
        base_dist[str(band)] = int(cnt)

    stmt = (
        select(
            EventLocalityPrediction,
            Locality.name.label("locality_name"),
            Taluka.name.label("taluka_name"),
        )
        .join(Locality, Locality.id == EventLocalityPrediction.locality_id)
        .outerjoin(Taluka, Taluka.id == Locality.taluka_id)
        .where(
            EventLocalityPrediction.flood_event_id == event_id,
            EventLocalityPrediction.model_run_id == model_run.id,
        )
    )
    if risk_category is not None:
        stmt = stmt.where(EventLocalityPrediction.risk_category == risk_category)
    if taluka_id is not None:
        stmt = stmt.where(Locality.taluka_id == taluka_id)

    total = int(
        db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    )
    rows = db.execute(
        stmt.order_by(EventLocalityPrediction.risk_score.desc())
        .limit(limit)
        .offset(offset)
    ).all()

    return EventPredictionsResponse(
        flood_event_id=str(event.id),
        event_name=event.event_name,
        model_run=_serialize_model_run(model_run),
        risk_distribution=base_dist,
        readiness_status=readiness.status,
        blockers=readiness.blockers,
        items=[
            _serialize_prediction(pred, str(loc_name), t_name, model_run)
            for pred, loc_name, t_name in rows
        ],
        pagination=PaginationMeta(total=total, limit=limit, offset=offset),
    )


@router.get(
    "/events/{event_id}/localities/{locality_id}",
    response_model=EventLocalityPredictionItem,
)
def get_locality_event_prediction_detail(
    event_id: uuid.UUID,
    locality_id: int,
    db: Annotated[Session, Depends(get_db)],
    model_run_id: Annotated[uuid.UUID | None, Query()] = None,
) -> EventLocalityPredictionItem:
    """Return single-locality prediction details, SHAP/sensitivity drivers, and warnings."""
    stmt = (
        select(
            EventLocalityPrediction,
            Locality.name.label("locality_name"),
            Taluka.name.label("taluka_name"),
            PredictionModelRun,
        )
        .join(Locality, Locality.id == EventLocalityPrediction.locality_id)
        .outerjoin(Taluka, Taluka.id == Locality.taluka_id)
        .join(PredictionModelRun, PredictionModelRun.id == EventLocalityPrediction.model_run_id)
        .where(
            EventLocalityPrediction.flood_event_id == event_id,
            EventLocalityPrediction.locality_id == locality_id,
        )
    )
    if model_run_id is not None:
        stmt = stmt.where(EventLocalityPrediction.model_run_id == model_run_id)
    else:
        stmt = stmt.order_by(PredictionModelRun.created_at.desc())

    row = db.execute(stmt.limit(1)).first()
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No event prediction found for this locality.",
        )
    pred, loc_name, taluka_name, model_run = row
    return _serialize_prediction(pred, str(loc_name), taluka_name, model_run)


@router.post("/events/{event_id}/score", response_model=dict[str, object])
def score_flood_event_endpoint(
    event_id: uuid.UUID,
    db: Annotated[Session, Depends(get_db)],
    _actor: Annotated[ActorContext, Depends(require_operator)],
    model_run_id: Annotated[uuid.UUID, Query()],
) -> dict[str, object]:
    """Score all localities for an event using a completed serialized model artifact."""
    import joblib

    run_record = db.scalar(select(PredictionModelRun).where(PredictionModelRun.id == model_run_id))
    if run_record is None or run_record.status != "completed" or not run_record.artifact_ref:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Completed model run with artifact not found.",
        )
    artifact_file = Path("data") / "models" / Path(run_record.artifact_ref).name
    if not artifact_file.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Serialized model artifact missing from model store.",
        )

    rows = build_event_feature_matrix(db, event_id)
    bundle = joblib.load(artifact_file)
    preds = score_event_localities(db, run_record, bundle, rows)
    return {
        "flood_event_id": str(event_id),
        "model_run_id": str(run_record.id),
        "predictions_created": len(preds),
    }
