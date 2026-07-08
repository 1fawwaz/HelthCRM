"""
Pydantic schemas for Interaction request/response bodies.

We use `import datetime as dt` (rather than `from datetime import date,
datetime`) project-wide for consistency with modules that do have fields
literally named `date`, avoiding any risk of shadowing.
"""
import datetime as dt
import uuid

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.interaction import InteractionType, Sentiment
from app.schemas.hcp import HCPRead


class InteractionBase(BaseModel):
    interaction_type: InteractionType = InteractionType.IN_PERSON
    meeting_date: dt.date
    duration_minutes: int | None = Field(default=None, ge=0, le=1440)
    products: list[str] | None = None
    samples_shared: list[str] | None = None
    brochures_shared: list[str] | None = None
    competitor_mentioned: str | None = None
    sentiment: Sentiment | None = None
    summary: str | None = None
    notes: str | None = None
    followup_date: dt.date | None = None

    @field_validator("followup_date")
    @classmethod
    def followup_after_meeting(cls, v: dt.date | None, info):
        meeting_date_value = info.data.get("meeting_date")
        if v and meeting_date_value and v < meeting_date_value:
            raise ValueError("followup_date cannot be before meeting_date")
        return v


class InteractionCreate(InteractionBase):
    hcp_id: uuid.UUID | None = None
    # Allows creating an HCP inline when hcp_id is not yet known (e.g. from AI chat)
    hcp_name: str | None = None
    hcp_specialty: str | None = None
    hcp_hospital: str | None = None
    hcp_city: str | None = None
    ai_confidence: float | None = Field(default=None, ge=0, le=1)
    source: str = "manual"


class InteractionUpdate(BaseModel):
    """All fields optional — used for both manual PUT edits and the AI EditInteraction tool."""

    interaction_type: InteractionType | None = None
    meeting_date: dt.date | None = None
    duration_minutes: int | None = None
    products: list[str] | None = None
    samples_shared: list[str] | None = None
    brochures_shared: list[str] | None = None
    competitor_mentioned: str | None = None
    sentiment: Sentiment | None = None
    summary: str | None = None
    notes: str | None = None
    followup_date: dt.date | None = None


class InteractionRead(InteractionBase):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    hcp_id: uuid.UUID
    ai_confidence: float | None = None
    source: str
    created_at: dt.datetime
    updated_at: dt.datetime


class InteractionWithHCP(InteractionRead):
    hcp: HCPRead
