"""
CRUD operations for the HCP entity.
"""
import uuid

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.models.hcp import HCP
from app.models.interaction import Interaction
from app.schemas.hcp import HCPCreate, HCPUpdate


def get(db: Session, hcp_id: uuid.UUID) -> HCP | None:
    return db.get(HCP, hcp_id)


def get_by_name(db: Session, name: str) -> HCP | None:
    """Case-insensitive exact match — used to dedupe HCPs extracted by the AI agent."""
    stmt = select(HCP).where(func.lower(HCP.name) == name.strip().lower())
    return db.execute(stmt).scalar_one_or_none()


def find_best_match(db: Session, name: str) -> HCP | None:
    """Fuzzy-ish fallback: case-insensitive substring match, used when the AI's
    extracted name doesn't exactly match an existing record (e.g. 'Dr John' vs
    'Dr. John Smith')."""
    stmt = select(HCP).where(HCP.name.ilike(f"%{name.strip()}%"))
    return db.execute(stmt).scalars().first()


def list_all(
    db: Session, search: str | None = None, skip: int = 0, limit: int = 100
) -> list[HCP]:
    stmt = select(HCP)
    if search:
        like = f"%{search}%"
        stmt = stmt.where(
            or_(
                HCP.name.ilike(like),
                HCP.specialty.ilike(like),
                HCP.hospital.ilike(like),
                HCP.city.ilike(like),
            )
        )
    stmt = stmt.order_by(HCP.name).offset(skip).limit(limit)
    return list(db.execute(stmt).scalars().all())


def create(db: Session, payload: HCPCreate) -> HCP:
    hcp = HCP(**payload.model_dump())
    db.add(hcp)
    db.commit()
    db.refresh(hcp)
    return hcp


def get_or_create(
    db: Session,
    name: str,
    specialty: str | None = None,
    hospital: str | None = None,
    city: str | None = None,
) -> HCP:
    """Used by the LogInteraction tool: reuse an existing HCP record if the
    extracted name matches one, otherwise create a new one."""
    existing = get_by_name(db, name) or find_best_match(db, name)
    if existing:
        # Backfill any newly-learned details without overwriting known values
        changed = False
        if specialty and not existing.specialty:
            existing.specialty = specialty
            changed = True
        if hospital and not existing.hospital:
            existing.hospital = hospital
            changed = True
        if city and not existing.city:
            existing.city = city
            changed = True
        if changed:
            db.commit()
            db.refresh(existing)
        return existing

    hcp = HCP(name=name, specialty=specialty, hospital=hospital, city=city)
    db.add(hcp)
    db.commit()
    db.refresh(hcp)
    return hcp


def update(db: Session, hcp: HCP, payload: HCPUpdate) -> HCP:
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(hcp, field, value)
    db.commit()
    db.refresh(hcp)
    return hcp


def get_stats(db: Session, hcp_id: uuid.UUID) -> dict:
    """Aggregate stats used to enrich HCP list/detail views."""
    total = db.execute(
        select(func.count(Interaction.id)).where(Interaction.hcp_id == hcp_id)
    ).scalar_one()
    last_interaction = db.execute(
        select(func.max(Interaction.meeting_date)).where(Interaction.hcp_id == hcp_id)
    ).scalar_one()
    last_followup = db.execute(
        select(func.max(Interaction.followup_date)).where(Interaction.hcp_id == hcp_id)
    ).scalar_one()
    return {
        "total_interactions": total or 0,
        "last_interaction_date": last_interaction,
        "last_followup_date": last_followup,
    }
