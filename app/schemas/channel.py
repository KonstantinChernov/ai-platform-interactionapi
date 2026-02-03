"""Channel schemas for API request/response."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class ChannelBase(BaseModel):
    """Base schema with common channel fields."""

    name: str = Field(..., min_length=1, max_length=255, description="Channel name", examples=["Main Channel"])
    aiph_project: str | None = Field(default=None, max_length=255, description="AIPH project identifier")
    mapping: str | None = Field(default=None, max_length=255, description="Channel mapping configuration")
    agent: str | None = Field(default=None, max_length=255, description="Agent identifier")
    script: str | None = Field(default=None, max_length=255, description="Script identifier")
    is_operator: bool = Field(default=False, description="Whether this is an operator channel")
    is_test: bool = Field(default=False, description="Whether this is a test channel")
    is_active: bool = Field(default=True, description="Whether the channel is active")


class ChannelCreate(ChannelBase):
    """Schema for creating a new channel."""

    project_id: UUID = Field(..., description="Project ID this channel belongs to")


class ChannelUpdate(BaseModel):
    """Schema for updating an existing channel. All fields optional."""

    name: str | None = Field(default=None, min_length=1, max_length=255, description="Channel name")
    aiph_project: str | None = Field(default=None, max_length=255, description="AIPH project identifier")
    mapping: str | None = Field(default=None, max_length=255, description="Channel mapping configuration")
    agent: str | None = Field(default=None, max_length=255, description="Agent identifier")
    script: str | None = Field(default=None, max_length=255, description="Script identifier")
    is_operator: bool | None = Field(default=None, description="Whether this is an operator channel")
    is_test: bool | None = Field(default=None, description="Whether this is a test channel")
    is_active: bool | None = Field(default=None, description="Whether the channel is active")
    project_id: UUID | None = Field(default=None, description="Project ID this channel belongs to")


class ChannelResponse(ChannelBase):
    """Schema for channel response."""

    id: UUID = Field(..., description="Channel unique identifier")
    project_id: UUID = Field(..., description="Project ID this channel belongs to")
    created_at: datetime = Field(..., description="Creation timestamp")
    updated_at: datetime = Field(..., description="Last update timestamp")

    model_config = {"from_attributes": True}


class ChannelListResponse(BaseModel):
    """Paginated list of channels."""

    items: list[ChannelResponse]
    total: int = Field(..., description="Total number of channels", ge=0)
    offset: int = Field(..., description="Current offset", ge=0)
    limit: int = Field(..., description="Current limit", ge=1)
