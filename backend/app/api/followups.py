"""
FollowUp endpoints — powers the reminders/tasks list screen.
"""
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.crud import crud_followup
from app.database import get_db
from app.models.followup import FollowUpStatus
from app.schemas.followup import FollowUpUpdate, FollowUpWithContext

router = APIRouter(prefix="/followups", tags=["followups"])


@router.get("", response_model=list[FollowUpWithContext])
def list_followups(
    status: FollowUpStatus | None = None,
    skip: int = 0,
    limit: int = Query(default=100, le=500),
    db: Session = Depends(get_db),
):
    followups = crud_followup.list_all(db, status=status, skip=skip, limit=limit)
    return [
        FollowUpWithContext(
            id=f.id,
            interaction_id=f.interaction_id,
            date=f.date,
            status=f.status,
            notes=f.notes,
            created_at=f.created_at,
            updated_at=f.updated_at,
            hcp_name=f.interaction.hcp.name if f.interaction and f.interaction.hcp else "Unknown",
            hcp_id=f.interaction.hcp.id if f.interaction and f.interaction.hcp else None,
            interaction_summary=f.interaction.summary if f.interaction else None,
        )
        for f in followups
    ]


@router.put("/{followup_id}", response_model=FollowUpWithContext)
def update_followup(followup_id: uuid.UUID, payload: FollowUpUpdate, db: Session = Depends(get_db)):
    followup = crud_followup.get(db, followup_id)
    if not followup:
        raise HTTPException(status_code=404, detail="Follow-up not found.")
    updated = crud_followup.update(db, followup, payload)
    return FollowUpWithContext(
        id=updated.id,
        interaction_id=updated.interaction_id,
        date=updated.date,
        status=updated.status,
        notes=updated.notes,
        created_at=updated.created_at,
        updated_at=updated.updated_at,
        hcp_name=updated.interaction.hcp.name if updated.interaction and updated.interaction.hcp else "Unknown",
        hcp_id=updated.interaction.hcp.id if updated.interaction and updated.interaction.hcp else None,
        interaction_summary=updated.interaction.summary if updated.interaction else None,
    )
