"""Project schemas for API request/response."""

from datetime import datetime
from enum import StrEnum
from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field

from app.infra.db.models.enums import CrmType, DialogType


class FilterType(StrEnum):
    """Allowed filter types for dynamic filter configuration."""

    SINGLE_SELECT = "single-select"
    MULTI_SELECT = "multi-select"
    DATE = "date"
    RANGE = "range"
    DATE_RANGE = "date-range"


class FilterConfigItem(BaseModel):
    """Typed filter configuration item exposed in project responses."""

    field: str = Field(..., description="Filter field display name")
    type: FilterType = Field(..., description="Filter UI type")


INTERACTION_SHORT_RESPONSE_DEFAULT_COLUMNS: list[str] = [
    "id",
    "type",
    "source",
    "status",
    "start_time",
    "end_time",
    "duration",
    "dialog_length",
    "phone_number",
    "aiph_scenario_path",
    "hangup_reason",
    "result_call",
    "rating",
    "feedback",
    "is_empty",
    "is_problem",
    "is_error",
    "is_transfered_to_operator",
    "language",
    "project_id",
    "channel_id",
    "channel_name",
    "created_at",
    "duration_info",
    "score",
    "annotator_id",
]


class ProjectBase(BaseModel):
    """Base schema with common project fields."""

    name: str = Field(..., min_length=1, max_length=255, description="Project name", examples=["My Project"])
    description: str | None = Field(default=None, description="Project description", examples=["A sample project"])
    archived: bool = Field(default=False, description="Whether the project is archived")
    parent_id: UUID | None = Field(default=None, description="Parent project ID for hierarchy")
    crm: CrmType | None = Field(default=None, description="CRM type (DELTAM/GENESYS)")
    dialog_type: DialogType | None = Field(default=None, description="Dialog type (RASA/LLM)")
    filters: list[dict[str, Any]] | None = Field(
        default=None,
        description="Frontend filter descriptors (opaque JSON array)",
        examples=[[{"field": "status", "type": "select", "options": ["completed", "failed"]}]],
    )
    response_columns: list[str] | None = Field(
        default=None,
        description="InteractionShortResponse field names to include in list response",
        examples=[["id", "status", "phone_number", "start_time"]],
    )


class ProjectCreate(ProjectBase):
    """Schema for creating a new project."""

    pass


class ProjectUpdate(BaseModel):
    """Schema for updating an existing project. All fields optional."""

    name: str | None = Field(default=None, min_length=1, max_length=255, description="Project name")
    description: str | None = Field(default=None, description="Project description")
    archived: bool | None = Field(default=None, description="Whether the project is archived")
    parent_id: UUID | None = Field(default=None, description="Parent project ID for hierarchy")
    crm: CrmType | None = Field(default=None, description="CRM type (DELTAM/GENESYS)")
    dialog_type: DialogType | None = Field(default=None, description="Dialog type (RASA/LLM)")
    filters: list[dict[str, Any]] | None = Field(default=None, description="Frontend filter descriptors")
    response_columns: list[str] | None = Field(
        default=None, description="InteractionShortResponse field names to include in list response"
    )


class ProjectResponse(ProjectBase):
    """Schema for project response.

    Overrides ``filters`` to expose only ``field`` + ``type`` via FilterConfigItem,
    stripping internal keys (e.g. ``source``) that the frontend does not need.
    """

    id: UUID = Field(..., description="Project unique identifier")
    filters: list[FilterConfigItem] | None = Field(  # type: ignore[assignment]
        default=None,
        description="Typed filter configuration (field + type only)",
    )
    has_quality_control: bool = Field(
        default=False,
        description="Whether this project supports Quality Control (true if any channel contains 'collection')",
    )
    has_annotations: bool = Field(
        default=False,
        description="Whether this project supports Annotations (true if any channel contains 'collection')",
    )
    created_at: datetime = Field(..., description="Creation timestamp")
    updated_at: datetime = Field(..., description="Last update timestamp")

    model_config = {"from_attributes": True}


class ProjectListResponse(BaseModel):
    """Paginated list of projects."""

    items: list[ProjectResponse]
    total: int = Field(..., description="Total number of projects", ge=0)
    offset: int = Field(..., description="Current offset", ge=0)
    limit: int = Field(..., description="Current limit", ge=1)
