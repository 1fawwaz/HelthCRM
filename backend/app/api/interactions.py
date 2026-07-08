"""
Interaction endpoints — manual-form create/update/list/get, plus the
audit-log sub-resource used by the frontend's "history" / bonus audit view.
"""
import datetime as dt
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.crud import crud_audit_log, crud_hcp, crud_interaction
from app.database import get_db
from app.schemas.interaction import (
    InteractionCreate,
    InteractionRead,
    InteractionUpdate,
    InteractionWithHCP,
)

router = APIRouter(prefix="/interaction", tags=["interactions"])


@router.post("", response_model=InteractionWithHCP, status_code=201)
def create_interaction(payload: InteractionCreate, db: Session = Depends(get_db)):
    hcp_id = payload.hcp_id
    if not hcp_id:
        if not payload.hcp_name:
            raise HTTPException(
                status_code=422, detail="Either hcp_id or hcp_name must be provided."
            )
        hcp = crud_hcp.get_or_create(
            db,
            name=payload.hcp_name,
            specialty=payload.hcp_specialty,
            hospital=payload.hcp_hospital,
            city=payload.hcp_city,
        )
        hcp_id = hcp.id
    else:
        hcp = crud_hcp.get(db, hcp_id)
        if not hcp:
            raise HTTPException(status_code=404, detail="HCP not found.")

    interaction = crud_interaction.create(db, hcp_id=hcp_id, payload=payload)
    return crud_interaction.get(db, interaction.id)


@router.put("/{interaction_id}", response_model=InteractionWithHCP)
def update_interaction(
    interaction_id: uuid.UUID, payload: InteractionUpdate, db: Session = Depends(get_db)
):
    interaction = crud_interaction.get(db, interaction_id)
    if not interaction:
        raise HTTPException(status_code=404, detail="Interaction not found.")
    updated = crud_interaction.update(db, interaction, payload, changed_by="user")
    return crud_interaction.get(db, updated.id)


@router.get("", response_model=list[InteractionWithHCP])
def list_interactions(
    hcp_id: uuid.UUID | None = None,
    interaction_type: str | None = None,
    sentiment: str | None = None,
    date_from: dt.date | None = None,
    date_to: dt.date | None = None,
    skip: int = 0,
    limit: int = Query(default=100, le=500),
    db: Session = Depends(get_db),
):
    return crud_interaction.list_all(
        db,
        hcp_id=hcp_id,
        interaction_type=interaction_type,
        sentiment=sentiment,
        date_from=date_from,
        date_to=date_to,
        skip=skip,
        limit=limit,
    )


@router.get("/{interaction_id}", response_model=InteractionWithHCP)
def get_interaction(interaction_id: uuid.UUID, db: Session = Depends(get_db)):
    interaction = crud_interaction.get(db, interaction_id)
    if not interaction:
        raise HTTPException(status_code=404, detail="Interaction not found.")
    return interaction


@router.get("/{interaction_id}/audit-log")
def get_interaction_audit_log(interaction_id: uuid.UUID, db: Session = Depends(get_db)):
    interaction = crud_interaction.get(db, interaction_id)
    if not interaction:
        raise HTTPException(status_code=404, detail="Interaction not found.")
    logs = crud_audit_log.list_for_interaction(db, interaction_id)
    return [
        {
            "id": str(log.id),
            "field_name": log.field_name,
            "old_value": log.old_value,
            "new_value": log.new_value,
            "changed_by": log.changed_by,
            "change_reason": log.change_reason,
            "created_at": log.created_at.isoformat(),
        }
        for log in logs
    ]


@router.delete("/{interaction_id}", status_code=204)
def delete_interaction(interaction_id: uuid.UUID, db: Session = Depends(get_db)):
    interaction = crud_interaction.get(db, interaction_id)
    if not interaction:
        raise HTTPException(status_code=404, detail="Interaction not found.")
    crud_interaction.delete(db, interaction)
