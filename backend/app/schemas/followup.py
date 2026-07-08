"""
Pydantic schemas for FollowUp request/response bodies.

Note on naming: we import the `datetime` module as `dt` and reference
`dt.date` / `dt.datetime` explicitly, rather than `from datetime import date`,
because several models/schemas in this project have a field literally named
`date` (e.g. FollowUp.date). Importing the bare `date` class would be shadowed
by that field name inside the class body, which previously caused a
`TypeError: unsupported operand type(s) for |` at class-definition time.
"""
import datetime as dt
import uuid

from pydantic import BaseModel, ConfigDict

from app.models.followup import FollowUpStatus


class FollowUpBase(BaseModel):
    date: dt.date
    status: FollowUpStatus = FollowUpStatus.PENDING
    notes: str | None = None


class FollowUpCreate(FollowUpBase):
    interaction_id: uuid.UUID


class FollowUpUpdate(BaseModel):
    date: dt.date | None = None
    status: FollowUpStatus | None = None
    notes: str | None = None


class FollowUpRead(FollowUpBase):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    interaction_id: uuid.UUID
    created_at: dt.datetime
    updated_at: dt.datetime


class FollowUpWithContext(FollowUpRead):
    """Enriched follow-up for the /followups list screen."""

    hcp_name: str
    hcp_id: uuid.UUID
    interaction_summary: str | None = None
