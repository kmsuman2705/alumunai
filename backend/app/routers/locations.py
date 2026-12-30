from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import require_roles
from ..models import District, Mandal, Role, School, State, User
from ..schemas import DistrictOut, MandalIn, MandalOut, NameIn, StateOut

router = APIRouter(tags=["locations"])
STATE_NAME = "Andhra Pradesh"


def get_state(db: Session) -> State:
    state = db.scalar(select(State).where(State.name == STATE_NAME))
    if not state:
        raise HTTPException(500, "Location data has not been seeded")
    return state


def validate_location(db: Session, district_id: int, mandal_id: int) -> State:
    """The portal is limited to Andhra Pradesh: district must be in AP and mandal in district."""
    state = get_state(db)
    district = db.get(District, district_id)
    if not district or district.state_id != state.id:
        raise HTTPException(400, "District must be a district of Andhra Pradesh")
    mandal = db.get(Mandal, mandal_id)
    if not mandal or mandal.district_id != district_id:
        raise HTTPException(400, "Mandal does not belong to the selected district")
    return state


@router.get("/locations/state", response_model=StateOut)
def state(db: Session = Depends(get_db)):
    return get_state(db)


@router.get("/locations/districts", response_model=list[DistrictOut])
def districts(db: Session = Depends(get_db)):
    return db.scalars(select(District).where(District.state_id == get_state(db).id).order_by(District.name)).all()


@router.get("/locations/mandals", response_model=list[MandalOut])
def mandals(district_id: int, db: Session = Depends(get_db)):
    return db.scalars(select(Mandal).where(Mandal.district_id == district_id).order_by(Mandal.name)).all()


# ---- admin maintenance of the location lists ----
@router.post("/admin/locations/districts", response_model=DistrictOut, status_code=201)
def add_district(data: NameIn, db: Session = Depends(get_db), _: User = Depends(require_roles(Role.ADMIN))):
    d = District(state_id=get_state(db).id, name=data.name.strip())
    db.add(d)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "District already exists")
    return d


@router.post("/admin/locations/mandals", response_model=MandalOut, status_code=201)
def add_mandal(data: MandalIn, db: Session = Depends(get_db), _: User = Depends(require_roles(Role.ADMIN))):
    if not db.get(District, data.district_id):
        raise HTTPException(400, "District not found")
    m = Mandal(district_id=data.district_id, name=data.name.strip())
    db.add(m)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Mandal already exists in this district")
    return m


@router.delete("/admin/locations/mandals/{mandal_id}", status_code=204)
def delete_mandal(mandal_id: int, db: Session = Depends(get_db), _: User = Depends(require_roles(Role.ADMIN))):
    m = db.get(Mandal, mandal_id)
    if not m:
        raise HTTPException(404, "Mandal not found")
    if db.scalar(select(School.id).where(School.mandal_id == mandal_id).limit(1)):
        raise HTTPException(409, "Mandal is used by a school")
    db.delete(m)
    db.commit()
