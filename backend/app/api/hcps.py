"""
HCP endpoints.
"""
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.crud import crud_hcp
from app.database import get_db
from app.schemas.hcp import HCPCreate, HCPRead, HCPUpdate, HCPWithStats

router = APIRouter(prefix="/hcp", tags=["hcps"])


@router.post("", response_model=HCPRead, status_code=201)
def create_hcp(payload: HCPCreate, db: Session = Depends(get_db)):
    existing = crud_hcp.get_by_name(db, payload.name)
    if existing:
        raise HTTPException(status_code=409, detail="An HCP with this name already exists.")
    return crud_hcp.create(db, payload)


@router.get("", response_model=list[HCPWithStats])
def list_hcps(
    search: str | None = Query(default=None),
    skip: int = 0,
    limit: int = Query(default=100, le=500),
    db: Session = Depends(get_db),
):
    hcps = crud_hcp.list_all(db, search=search, skip=skip, limit=limit)
    results = []
    for hcp in hcps:
        stats = crud_hcp.get_stats(db, hcp.id)
        results.append(
            HCPWithStats(
                id=hcp.id,
                name=hcp.name,
                specialty=hcp.specialty,
                hospital=hcp.hospital,
                city=hcp.city,
                created_at=hcp.created_at,
                updated_at=hcp.updated_at,
                **stats,
            )
        )
    return results


@router.get("/{hcp_id}", response_model=HCPWithStats)
def get_hcp(hcp_id: uuid.UUID, db: Session = Depends(get_db)):
    hcp = crud_hcp.get(db, hcp_id)
    if not hcp:
        raise HTTPException(status_code=404, detail="HCP not found.")
    stats = crud_hcp.get_stats(db, hcp.id)
    return HCPWithStats(
        id=hcp.id,
        name=hcp.name,
        specialty=hcp.specialty,
        hospital=hcp.hospital,
        city=hcp.city,
        created_at=hcp.created_at,
        updated_at=hcp.updated_at,
        **stats,
    )


@router.put("/{hcp_id}", response_model=HCPRead)
def update_hcp(hcp_id: uuid.UUID, payload: HCPUpdate, db: Session = Depends(get_db)):
    hcp = crud_hcp.get(db, hcp_id)
    if not hcp:
        raise HTTPException(status_code=404, detail="HCP not found.")
    return crud_hcp.update(db, hcp, payload)
