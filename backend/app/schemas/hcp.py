"""
Pydantic schemas for HCP request/response bodies.
"""
import datetime as dt
import uuid

from pydantic import BaseModel, ConfigDict, Field


class HCPBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    specialty: str | None = Field(default=None, max_length=255)
    hospital: str | None = Field(default=None, max_length=255)
    city: str | None = Field(default=None, max_length=255)


class HCPCreate(HCPBase):
    pass


class HCPUpdate(BaseModel):
    name: str | None = None
    specialty: str | None = None
    hospital: str | None = None
    city: str | None = None


class HCPRead(HCPBase):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: dt.datetime
    updated_at: dt.datetime


class HCPWithStats(HCPRead):
    """HCP enriched with relationship metadata for LookupHCPHistory tool / list views."""

    total_interactions: int = 0
    # These are DATE columns (Interaction.meeting_date / .followup_date) aggregated
    # via func.max, so they resolve to `date`, not `datetime` — typed accordingly.
    last_interaction_date: dt.date | None = None
    last_followup_date: dt.date | None = None
