"""
CRUD operations for the FollowUp entity.
"""
import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models.followup import FollowUp, FollowUpStatus
from app.models.interaction import Interaction
from app.schemas.followup import FollowUpCreate, FollowUpUpdate


def get(db: Session, followup_id: uuid.UUID) -> FollowUp | None:
    return db.get(FollowUp, followup_id)


def list_all(
    db: Session,
    status: FollowUpStatus | None = None,
    skip: int = 0,
    limit: int = 100,
) -> list[FollowUp]:
    stmt = (
        select(FollowUp)
        .options(joinedload(FollowUp.interaction).joinedload(Interaction.hcp))
        .order_by(FollowUp.date.asc())
    )
    if status:
        stmt = stmt.where(FollowUp.status == status)
    stmt = stmt.offset(skip).limit(limit)
    return list(db.execute(stmt).unique().scalars().all())


def create(db: Session, payload: FollowUpCreate) -> FollowUp:
    followup = FollowUp(**payload.model_dump())
    db.add(followup)
    db.commit()
    db.refresh(followup)
    return followup


def update(db: Session, followup: FollowUp, payload: FollowUpUpdate) -> FollowUp:
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(followup, field, value)
    db.commit()
    db.refresh(followup)
    return followup
