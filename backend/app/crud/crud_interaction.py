"""
CRUD operations for the Interaction entity.
"""
import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.crud import crud_audit_log
from app.models.interaction import Interaction
from app.schemas.interaction import InteractionCreate, InteractionUpdate


def get(db: Session, interaction_id: uuid.UUID) -> Interaction | None:
    stmt = (
        select(Interaction)
        .options(joinedload(Interaction.hcp))
        .where(Interaction.id == interaction_id)
    )
    return db.execute(stmt).scalar_one_or_none()


def list_all(
    db: Session,
    hcp_id: uuid.UUID | None = None,
    interaction_type: str | None = None,
    sentiment: str | None = None,
    date_from=None,
    date_to=None,
    skip: int = 0,
    limit: int = 100,
) -> list[Interaction]:
    stmt = select(Interaction).options(joinedload(Interaction.hcp))
    if hcp_id:
        stmt = stmt.where(Interaction.hcp_id == hcp_id)
    if interaction_type:
        stmt = stmt.where(Interaction.interaction_type == interaction_type)
    if sentiment:
        stmt = stmt.where(Interaction.sentiment == sentiment)
    if date_from:
        stmt = stmt.where(Interaction.meeting_date >= date_from)
    if date_to:
        stmt = stmt.where(Interaction.meeting_date <= date_to)
    stmt = stmt.order_by(Interaction.meeting_date.desc()).offset(skip).limit(limit)
    return list(db.execute(stmt).unique().scalars().all())


def list_by_hcp(db: Session, hcp_id: uuid.UUID, limit: int = 50) -> list[Interaction]:
    stmt = (
        select(Interaction)
        .where(Interaction.hcp_id == hcp_id)
        .order_by(Interaction.meeting_date.desc())
        .limit(limit)
    )
    return list(db.execute(stmt).scalars().all())


def create(db: Session, hcp_id: uuid.UUID, payload: InteractionCreate) -> Interaction:
    data = payload.model_dump(
        exclude={"hcp_id", "hcp_name", "hcp_specialty", "hcp_hospital", "hcp_city"}
    )
    interaction = Interaction(hcp_id=hcp_id, **data)
    db.add(interaction)
    db.commit()
    db.refresh(interaction)
    return interaction


def update(
    db: Session,
    interaction: Interaction,
    payload: InteractionUpdate,
    changed_by: str = "user",
    change_reason: str | None = None,
) -> Interaction:
    """Applies only the fields explicitly set in the payload (partial update),
    and writes an AuditLog row per changed field."""
    changes = payload.model_dump(exclude_unset=True)
    for field, new_value in changes.items():
        old_value = getattr(interaction, field)
        if old_value == new_value:
            continue
        crud_audit_log.create(
            db,
            interaction_id=interaction.id,
            field_name=field,
            old_value=str(old_value) if old_value is not None else None,
            new_value=str(new_value) if new_value is not None else None,
            changed_by=changed_by,
            change_reason=change_reason,
        )
        setattr(interaction, field, new_value)

    db.commit()
    db.refresh(interaction)
    return interaction


def delete(db: Session, interaction: Interaction) -> None:
    db.delete(interaction)
    db.commit()
