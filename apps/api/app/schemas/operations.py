"""Pydantic v2 request and response schemas for Phase D operational coordination APIs."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator, model_validator

from app.schemas.geography import PaginationMeta

_UNSAFE_URL_PREFIXES = ("javascript:", "vbscript:", "data:")


def _sanitize_evidence_list(refs: list[str] | None) -> list[str]:
    if refs is None:
        return []
    cleaned: list[str] = []
    for raw in refs[:25]:
        val = raw.strip()
        if not val:
            continue
        if len(val) > 300:
            raise ValueError("Evidence reference exceeds 300 characters.")
        if val.lower().startswith(_UNSAFE_URL_PREFIXES):
            raise ValueError("Unsupported unsafe URI scheme in evidence reference.")
        cleaned.append(val)
    return cleaned


def _check_paired_coords(lon: float | None, lat: float | None) -> None:
    if (lon is None) != (lat is None):
        raise ValueError("Both longitude and latitude must be provided together.")

UserRoleLiteral = Literal[
    "admin",
    "ddma_officer",
    "control_room_operator",
    "field_responder",
    "ngo_coordinator",
    "readonly_reviewer",
]

IncidentCategoryLiteral = Literal[
    "flooding",
    "waterlogging",
    "infrastructure_damage",
    "road_obstruction",
    "shelter_request",
    "medical_assistance",
    "other_emergency",
]

HazardTypeLiteral = Literal[
    "riverine_flood",
    "flash_flood",
    "infrastructure",
    "multi_hazard",
    "other",
]

SeverityLiteral = Literal["low", "moderate", "high", "critical"]

IncidentStatusLiteral = Literal[
    "draft",
    "reported",
    "under_review",
    "verified",
    "active",
    "assigned",
    "in_progress",
    "resolved",
    "closed",
    "rejected",
]

ShelterFacilityLiteral = Literal[
    "school",
    "community_hall",
    "cyclone_shelter",
    "relief_camp",
    "hospital_annex",
    "other",
]

ShelterStatusLiteral = Literal[
    "unverified",
    "operational",
    "limited_capacity",
    "full",
    "temporarily_closed",
]

ResourceCategoryLiteral = Literal[
    "ambulance",
    "rescue_vehicle",
    "boat",
    "medical_supplies",
    "food_supplies",
    "water_supplies",
    "rescue_equipment",
    "personnel",
    "other",
]

ResourceStatusLiteral = Literal[
    "available",
    "reserved",
    "assigned",
    "deployed",
    "unavailable",
    "maintenance",
]

AssignmentStatusLiteral = Literal[
    "pending",
    "accepted",
    "declined",
    "en_route",
    "on_scene",
    "in_progress",
    "completed",
    "cancelled",
]

RoadClosureStatusLiteral = Literal[
    "reported",
    "under_review",
    "verified_closed",
    "partially_closed",
    "reopened",
    "rejected",
]


# ---------------------------------------------------------------------------
# Module A: Authentication & RBAC
# ---------------------------------------------------------------------------


class LoginRequest(BaseModel):
    username: str = Field(min_length=2, max_length=160)
    password: str = Field(min_length=6, max_length=256)


class UserAccountItem(BaseModel):
    id: str
    username: str
    email: str
    full_name: str
    role: str
    organization: str | None
    is_active: bool
    created_at: datetime


class UserCreateRequest(BaseModel):
    username: str = Field(min_length=3, max_length=64, pattern=r"^[a-zA-Z0-9._-]+$")
    email: str = Field(min_length=5, max_length=160)
    full_name: str = Field(min_length=2, max_length=120)
    role: UserRoleLiteral
    organization: str | None = Field(default=None, max_length=120)
    password: str = Field(min_length=8, max_length=256)


class UserStatusUpdateRequest(BaseModel):
    is_active: bool | None = None
    role: UserRoleLiteral | None = None


class PasswordChangeRequest(BaseModel):
    current_password: str = Field(min_length=6, max_length=256)
    new_password: str = Field(min_length=10, max_length=256)


class AdminPasswordResetRequest(BaseModel):
    new_password: str = Field(min_length=10, max_length=256)
    reason: str | None = Field(default=None, max_length=500)


class ResponderRosterItem(BaseModel):
    id: str
    username: str
    full_name: str
    role: str
    organization: str | None
    is_active: bool


class SessionActorResponse(BaseModel):
    authenticated: bool
    actor_id: str
    role: str
    username: str | None
    full_name: str | None
    auth_method: str
    permissions: list[str]
    csrf_token: str | None = None


# ---------------------------------------------------------------------------
# Module B: Incident Management
# ---------------------------------------------------------------------------


class IncidentCreateRequest(BaseModel):
    title: str = Field(min_length=3, max_length=160)
    description: str = Field(min_length=5, max_length=4000)
    category: IncidentCategoryLiteral
    hazard_type: HazardTypeLiteral = "riverine_flood"
    severity: SeverityLiteral = "moderate"
    status: Literal["draft", "reported"] = "reported"
    locality_id: int | None = None
    lon: float | None = Field(default=None, ge=-180.0, le=180.0)
    lat: float | None = Field(default=None, ge=-90.0, le=90.0)
    source: str = Field(default="operator_entry", max_length=80)
    reporter_name: str | None = Field(default=None, max_length=120)
    reporter_contact: str | None = Field(default=None, max_length=120)
    evidence_references: list[str] = Field(default_factory=list)
    is_test_data: bool = False

    @field_validator("evidence_references")
    @classmethod
    def _val_evidence(cls, v: list[str]) -> list[str]:
        return _sanitize_evidence_list(v)

    @model_validator(mode="after")
    def _val_coords(self) -> IncidentCreateRequest:
        _check_paired_coords(self.lon, self.lat)
        return self


class PublicCitizenReportRequest(BaseModel):
    """Restricted public citizen incident submission (always unverified/reported)."""

    title: str = Field(min_length=5, max_length=160)
    description: str = Field(min_length=10, max_length=2500)
    category: IncidentCategoryLiteral
    hazard_type: HazardTypeLiteral = "riverine_flood"
    severity: Literal["low", "moderate", "high"] = "moderate"
    locality_id: int | None = None
    lon: float | None = Field(default=None, ge=-180.0, le=180.0)
    lat: float | None = Field(default=None, ge=-90.0, le=90.0)
    evidence_references: list[str] = Field(default_factory=list)

    @field_validator("evidence_references")
    @classmethod
    def _val_evidence(cls, v: list[str]) -> list[str]:
        return _sanitize_evidence_list(v)

    @model_validator(mode="after")
    def _val_coords(self) -> PublicCitizenReportRequest:
        _check_paired_coords(self.lon, self.lat)
        return self


class IncidentUpdateRequest(BaseModel):
    title: str | None = Field(default=None, min_length=3, max_length=160)
    description: str | None = Field(default=None, min_length=5, max_length=4000)
    severity: SeverityLiteral | None = None
    locality_id: int | None = None
    lon: float | None = Field(default=None, ge=-180.0, le=180.0)
    lat: float | None = Field(default=None, ge=-90.0, le=90.0)
    evidence_references: list[str] | None = None
    expected_version: int = Field(ge=1)

    @field_validator("evidence_references")
    @classmethod
    def _val_evidence(cls, v: list[str] | None) -> list[str] | None:
        return None if v is None else _sanitize_evidence_list(v)

    @model_validator(mode="after")
    def _val_coords(self) -> IncidentUpdateRequest:
        _check_paired_coords(self.lon, self.lat)
        return self


class IncidentVerifyRequest(BaseModel):
    note: str | None = Field(default=None, max_length=1000)
    evidence_references: list[str] = Field(default_factory=list)
    expected_version: int = Field(ge=1)


class IncidentRejectRequest(BaseModel):
    reason: str = Field(min_length=3, max_length=1000)
    expected_version: int = Field(ge=1)


class IncidentAssignOfficerRequest(BaseModel):
    officer_id: str
    note: str | None = Field(default=None, max_length=1000)
    expected_version: int = Field(ge=1)


class IncidentTransitionRequest(BaseModel):
    to_status: IncidentStatusLiteral
    note: str | None = Field(default=None, max_length=1000)
    expected_version: int = Field(ge=1)


class IncidentNoteRequest(BaseModel):
    note: str = Field(min_length=2, max_length=2000)
    evidence_references: list[str] = Field(default_factory=list)
    expected_version: int | None = Field(default=None, ge=1)

    @field_validator("evidence_references")
    @classmethod
    def _val_evidence(cls, v: list[str]) -> list[str]:
        return _sanitize_evidence_list(v)


class IncidentHistoryItem(BaseModel):
    id: str
    from_status: str | None
    to_status: str
    changed_by: str
    note: str | None
    evidence_references: list[str]
    created_at: datetime


class IncidentItem(BaseModel):
    id: str
    title: str
    description: str
    category: str
    hazard_type: str
    severity: str
    status: str
    verification_status: str
    locality_id: int | None
    locality_name: str | None
    geometry: dict[str, Any] | None
    source: str
    reporter_name: str | None
    reporter_contact: str | None
    evidence_references: list[str]
    assigned_officer_id: str | None
    assigned_officer_name: str | None
    rejection_reason: str | None
    is_test_data: bool = False
    version: int
    created_by: str
    created_at: datetime
    updated_at: datetime


class IncidentDetailResponse(IncidentItem):
    history: list[IncidentHistoryItem]


class IncidentListResponse(BaseModel):
    items: list[IncidentItem]
    pagination: PaginationMeta


# ---------------------------------------------------------------------------
# Module C: Shelter Management
# ---------------------------------------------------------------------------


class ShelterCreateRequest(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    address: str = Field(min_length=4, max_length=500)
    lon: float | None = Field(default=None, ge=-180.0, le=180.0)
    lat: float | None = Field(default=None, ge=-90.0, le=90.0)
    locality_id: int | None = None
    capacity: int = Field(ge=0, le=100000)
    current_occupancy: int = Field(default=0, ge=0, le=100000)
    facility_type: ShelterFacilityLiteral = "community_hall"
    accessibility_notes: str | None = Field(default=None, max_length=500)
    has_medical: bool = False
    has_water: bool = False
    has_food: bool = False
    has_electricity: bool = False
    data_source: str = Field(default="manual_entry", max_length=120)
    is_test_data: bool = False

    @model_validator(mode="after")
    def _val_coords(self) -> ShelterCreateRequest:
        _check_paired_coords(self.lon, self.lat)
        return self


class ShelterUpdateRequest(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=160)
    address: str | None = Field(default=None, min_length=4, max_length=500)
    capacity: int | None = Field(default=None, ge=0, le=100000)
    accessibility_notes: str | None = Field(default=None, max_length=500)
    has_medical: bool | None = None
    has_water: bool | None = None
    has_food: bool | None = None
    has_electricity: bool | None = None
    operational_status: ShelterStatusLiteral | None = None
    expected_version: int = Field(ge=1)


class ShelterVerifyRequest(BaseModel):
    operational_status: Literal["operational", "limited_capacity", "temporarily_closed"] = (
        "operational"
    )
    expected_version: int = Field(ge=1)


class ShelterOccupancyRequest(BaseModel):
    current_occupancy: int = Field(ge=0, le=100000)
    capacity: int | None = Field(default=None, ge=0, le=100000)
    expected_version: int = Field(ge=1)


class ShelterItem(BaseModel):
    id: str
    name: str
    address: str
    locality_id: int | None
    locality_name: str | None
    geometry: dict[str, Any] | None
    capacity: int
    current_occupancy: int
    available_capacity: int
    facility_type: str
    accessibility_notes: str | None
    has_medical: bool
    has_water: bool
    has_food: bool
    has_electricity: bool
    operational_status: str
    verification_status: str
    verified_by: str | None
    data_source: str
    is_test_data: bool = False
    version: int
    created_at: datetime
    updated_at: datetime


class ShelterListResponse(BaseModel):
    items: list[ShelterItem]
    pagination: PaginationMeta


# ---------------------------------------------------------------------------
# Module D & E: Resources & Assignments
# ---------------------------------------------------------------------------


class ResourceCreateRequest(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    category: ResourceCategoryLiteral
    quantity: float = Field(ge=0.0)
    unit: str = Field(default="unit", min_length=1, max_length=32)
    current_location_text: str | None = Field(default=None, max_length=160)
    lon: float | None = Field(default=None, ge=-180.0, le=180.0)
    lat: float | None = Field(default=None, ge=-90.0, le=90.0)
    locality_id: int | None = None
    responsible_organization: str = Field(min_length=2, max_length=120)
    availability_status: ResourceStatusLiteral = "available"
    is_test_data: bool = False

    @model_validator(mode="after")
    def _val_coords(self) -> ResourceCreateRequest:
        _check_paired_coords(self.lon, self.lat)
        return self


class ResourceUpdateRequest(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=160)
    quantity: float | None = Field(default=None, ge=0.0)
    current_location_text: str | None = Field(default=None, max_length=160)
    availability_status: ResourceStatusLiteral | None = None
    lon: float | None = Field(default=None, ge=-180.0, le=180.0)
    lat: float | None = Field(default=None, ge=-90.0, le=90.0)
    expected_version: int = Field(ge=1)

    @model_validator(mode="after")
    def _val_coords(self) -> ResourceUpdateRequest:
        _check_paired_coords(self.lon, self.lat)
        return self


class ResourceAssignRequest(BaseModel):
    incident_id: str
    responder_id: str | None = None
    note: str | None = Field(default=None, max_length=500)
    expected_version: int = Field(ge=1)


class ResourceReleaseRequest(BaseModel):
    note: str | None = Field(default=None, max_length=500)
    expected_version: int = Field(ge=1)


class ResourceHistoryItem(BaseModel):
    id: str
    action: str
    previous_status: str | None
    new_status: str
    incident_id: str | None
    actor_id: str
    note: str | None
    created_at: datetime


class ResourceItem(BaseModel):
    id: str
    name: str
    category: str
    quantity: float
    unit: str
    current_location_text: str | None
    locality_id: int | None
    geometry: dict[str, Any] | None
    availability_status: str
    responsible_organization: str
    assigned_incident_id: str | None
    assigned_responder_id: str | None
    is_test_data: bool = False
    version: int
    created_at: datetime
    updated_at: datetime


class ResourceDetailResponse(ResourceItem):
    history: list[ResourceHistoryItem]


class ResourceListResponse(BaseModel):
    items: list[ResourceItem]
    pagination: PaginationMeta


class AssignmentCreateRequest(BaseModel):
    incident_id: str
    responder_id: str | None = None
    resource_ids: list[str] = Field(default_factory=list)
    priority: SeverityLiteral = "high"
    operational_notes: str | None = Field(default=None, max_length=1500)


class AssignmentActionRequest(BaseModel):
    reason: str | None = Field(default=None, max_length=1000)
    expected_version: int = Field(ge=1)


class AssignmentProgressRequest(BaseModel):
    to_status: Literal["en_route", "on_scene", "in_progress", "completed"]
    operational_notes: str | None = Field(default=None, max_length=1500)
    expected_version: int = Field(ge=1)


class AssignmentHistoryItem(BaseModel):
    id: str
    from_status: str | None
    to_status: str
    changed_by: str
    reason: str | None
    created_at: datetime


class AssignmentItem(BaseModel):
    id: str
    incident_id: str
    incident_title: str | None
    responder_id: str | None
    responder_name: str | None
    resource_ids: list[str]
    resource_names: list[str]
    priority: str
    status: str
    assigned_by: str
    decline_reason: str | None
    operational_notes: str | None
    version: int
    created_at: datetime
    accepted_at: datetime | None
    started_at: datetime | None
    completed_at: datetime | None
    updated_at: datetime
    history: list[AssignmentHistoryItem] = Field(default_factory=list)


class AssignmentListResponse(BaseModel):
    items: list[AssignmentItem]
    pagination: PaginationMeta


# ---------------------------------------------------------------------------
# Module F: Road Closures
# ---------------------------------------------------------------------------


class RoadClosureCreateRequest(BaseModel):
    road_identifier: str = Field(min_length=2, max_length=160)
    reason: str = Field(min_length=3, max_length=1500)
    locality_id: int | None = None
    lon: float | None = Field(default=None, ge=-180.0, le=180.0)
    lat: float | None = Field(default=None, ge=-90.0, le=90.0)
    geometry: dict[str, Any] | None = None
    status: Literal["reported", "under_review"] = "reported"
    start_time: datetime | None = None
    expected_review_time: datetime | None = None
    evidence_references: list[str] = Field(default_factory=list)
    is_test_data: bool = False

    @field_validator("evidence_references")
    @classmethod
    def _val_evidence(cls, v: list[str]) -> list[str]:
        return _sanitize_evidence_list(v)

    @model_validator(mode="after")
    def _val_coords(self) -> RoadClosureCreateRequest:
        _check_paired_coords(self.lon, self.lat)
        return self


class RoadClosureUpdateRequest(BaseModel):
    reason: str | None = Field(default=None, min_length=3, max_length=1500)
    expected_review_time: datetime | None = None
    status: Literal["under_review", "verified_closed", "partially_closed"] | None = None
    expected_version: int = Field(ge=1)


class RoadClosureVerifyRequest(BaseModel):
    status: Literal["verified_closed", "partially_closed"] = "verified_closed"
    note: str | None = Field(default=None, max_length=500)
    expected_version: int = Field(ge=1)


class RoadClosureReopenRequest(BaseModel):
    note: str | None = Field(default=None, max_length=500)
    expected_version: int = Field(ge=1)


class RoadClosureHistoryItem(BaseModel):
    id: str
    from_status: str | None
    to_status: str
    changed_by: str
    note: str | None
    created_at: datetime


class RoadClosureItem(BaseModel):
    id: str
    road_identifier: str
    locality_id: int | None
    locality_name: str | None
    geometry: dict[str, Any] | None
    reason: str
    status: str
    verification_status: str
    start_time: datetime
    expected_review_time: datetime | None
    actual_reopening_time: datetime | None
    reported_by: str
    verified_by: str | None
    evidence_references: list[str]
    is_test_data: bool = False
    version: int
    created_at: datetime
    updated_at: datetime
    history: list[RoadClosureHistoryItem] = Field(default_factory=list)


class RoadClosureListResponse(BaseModel):
    items: list[RoadClosureItem]
    pagination: PaginationMeta


# ---------------------------------------------------------------------------
# Module G & I: Operations Dashboard Overview & Immutable Audit Ledger
# ---------------------------------------------------------------------------


class AuditEventItem(BaseModel):
    id: str
    actor_id: str
    actor_role: str
    action: str
    entity_type: str
    entity_id: str
    previous_state: dict[str, Any] | None
    new_state: dict[str, Any] | None
    reason: str | None
    request_id: str | None
    metadata: dict[str, Any]
    created_at: datetime


class AuditEventListResponse(BaseModel):
    items: list[AuditEventItem]
    pagination: PaginationMeta


class OperationsOverviewResponse(BaseModel):
    generated_at: datetime
    data_freshness_note: str
    access_mode: str = "officer"
    geographic_scope: dict[str, Any] = Field(default_factory=dict)
    national_context: dict[str, Any] = Field(default_factory=dict)
    incidents: dict[str, int]
    resources: dict[str, int]
    shelters: dict[str, int]
    road_closures: dict[str, int]
    data_quality: dict[str, Any] = Field(default_factory=dict)
    recent_incidents: list[IncidentItem]
    recent_assignments: list[AssignmentItem]
    recent_closures: list[RoadClosureItem]
    recent_audit: list[AuditEventItem]


# ---------------------------------------------------------------------------
# Phase D.1: Operational CSV/GeoJSON Import Pipeline & Contacts
# ---------------------------------------------------------------------------

OperationalImportCategoryLiteral = Literal[
    "shelters",
    "ambulances",
    "rescue_boats",
    "fire_rescue_vehicles",
    "medical_facilities",
    "rescue_personnel",
    "emergency_supplies",
    "road_closures",
    "control_room_contacts",
]


class OperationalImportPreviewRequest(BaseModel):
    category: OperationalImportCategoryLiteral
    source_format: Literal["csv", "geojson"]
    filename: str = Field(min_length=1, max_length=255)
    source_organization: str = Field(min_length=2, max_length=160)
    input_crs: Literal["EPSG:4326", "EPSG:32644"] = "EPSG:4326"
    last_verified_at: datetime | None = None
    is_test_data: bool = False
    content: str = Field(min_length=2, max_length=2_000_000)


class OperationalImportApproveRequest(BaseModel):
    approval_note: str | None = Field(default=None, max_length=500)


class OperationalImportErrorItem(BaseModel):
    row_number: int
    field: str
    message: str


class OperationalImportDuplicateItem(BaseModel):
    row_number: int
    identifier: str
    match_type: str
    existing_id: str | None = None


class OperationalImportBatchItem(BaseModel):
    id: str
    category: str
    source_format: str
    filename: str
    file_checksum_sha256: str
    source_organization: str
    last_verified_at: datetime | None
    input_crs: str
    is_test_data: bool
    status: str
    total_rows: int
    valid_rows: int
    invalid_rows: int
    duplicate_rows: int
    validation_errors: list[OperationalImportErrorItem]
    duplicate_details: list[OperationalImportDuplicateItem]
    preview_sample: list[dict[str, Any]]
    uploaded_by: str
    approved_by: str | None
    approval_note: str | None
    created_at: datetime
    published_at: datetime | None


class OperationalImportBatchListResponse(BaseModel):
    items: list[OperationalImportBatchItem]
    pagination: PaginationMeta


class ControlRoomContactCreateRequest(BaseModel):
    organization: str = Field(min_length=2, max_length=160)
    role_title: str = Field(min_length=2, max_length=160)
    contact_name: str | None = Field(default=None, max_length=120)
    phone_number: str | None = Field(default=None, max_length=48)
    alternate_phone: str | None = Field(default=None, max_length=48)
    email: str | None = Field(default=None, max_length=160)
    taluka_scope: str | None = Field(default=None, max_length=120)
    source_dataset: str = Field(default="manual_entry", min_length=2, max_length=120)
    last_verified_at: datetime | None = None
    is_test_data: bool = False


class ControlRoomContactItem(BaseModel):
    id: str
    organization: str
    role_title: str
    contact_name: str | None
    phone_number: str | None
    alternate_phone: str | None
    email: str | None
    taluka_scope: str | None
    verification_status: str
    source_dataset: str
    last_verified_at: datetime | None
    is_active: bool
    is_test_data: bool
    created_at: datetime
    updated_at: datetime


class ControlRoomContactListResponse(BaseModel):
    items: list[ControlRoomContactItem]
    pagination: PaginationMeta

