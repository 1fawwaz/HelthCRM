"""
CRUD operations for AuditLog.
"""
import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.audit_log import AuditLog


def create(
    db: Session,
    interaction_id: uuid.UUID,
    field_name: str,
    old_value: str | None,
    new_value: str | None,
    changed_by: str = "user",
    change_reason: str | None = None,
) -> AuditLog:
    entry = AuditLog(
        interaction_id=interaction_id,
        field_name=field_name,
        old_value=old_value,
        new_value=new_value,
        changed_by=changed_by,
        change_reason=change_reason,
    )
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return entry


def list_for_interaction(db: Session, interaction_id: uuid.UUID) -> list[AuditLog]:
    stmt = (
        select(AuditLog)
        .where(AuditLog.interaction_id == interaction_id)
        .order_by(AuditLog.created_at.desc())
    )
    return list(db.execute(stmt).scalars().all())
