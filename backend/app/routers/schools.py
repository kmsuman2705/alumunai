from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import (current_user, ensure_manage_school, ensure_school_visible, meo_in_jurisdiction,
                    optional_user, require_roles, school_visibility_filter)
from ..models import AlumniProfile, RegStatus, Role, School, User
from ..schemas import HmMessageOut, RejectIn, SchoolCreate, SchoolOut, SchoolUpdate
from .locations import validate_location

router = APIRouter(prefix="/schools", tags=["schools"])

ADMIN_ONLY_FIELDS = {"name", "code", "district_id", "mandal_id"}  # a head master cannot change these
S = RegStatus


def headmaster_map(db: Session, school_ids: list[int]) -> dict[int, User]:
    """school_id -> the head master mapped to it (one active, non-rejected head master per school)."""
    if not school_ids:
        return {}
    rows = db.scalars(select(User).where(
        User.role == Role.HEADMASTER.value, User.is_active.is_(True),
        User.status.in_([S.PENDING.value, S.APPROVED.value]), User.school_id.in_(school_ids)).order_by(User.id)).all()
    result: dict[int, User] = {}
    for u in rows:
        result.setdefault(u.school_id, u)
    return result


def school_out(school: School, viewer: Optional[User], hms: dict[int, User]) -> SchoolOut:
    out = SchoolOut.model_validate(school)
    hm = hms.get(school.id)
    # A head master who is still awaiting approval is only shown to the officials who approve him
    if hm and (hm.status == S.APPROVED.value or (viewer and viewer.role in (Role.ADMIN.value, Role.MEO.value))):
        out.headmaster_id = hm.id
        out.headmaster_name = f"{hm.first_name} {hm.last_name}".strip()
        out.headmaster_status = hm.status
    return out


def _meo_covers(meo: User, district_id: int, mandal_id: int) -> bool:
    return district_id == meo.district_id and (meo.mandal_id is None or mandal_id == meo.mandal_id)


@router.get("", response_model=list[SchoolOut])
def list_schools(district_id: Optional[int] = None, mandal_id: Optional[int] = None, status: Optional[str] = None,
                 q: Optional[str] = None, db: Session = Depends(get_db), viewer: Optional[User] = Depends(optional_user)):
    """Public (the registration form needs it) but only approved schools are listed, plus the schools an
    admin / MEO / head master is responsible for."""
    stmt = select(School).where(school_visibility_filter(viewer)).order_by(School.name)
    if district_id:
        stmt = stmt.where(School.district_id == district_id)
    if mandal_id:
        stmt = stmt.where(School.mandal_id == mandal_id)
    if status:
        if status not in {s.value for s in S}:
            raise HTTPException(400, "Unknown status")
        stmt = stmt.where(School.status == status)
    if q:
        like = f"%{q.strip()}%"
        stmt = stmt.where(or_(School.name.ilike(like), School.code.ilike(like), School.village.ilike(like)))
    schools = db.scalars(stmt.limit(500)).all()
    hms = headmaster_map(db, [s.id for s in schools])
    return [school_out(s, viewer, hms) for s in schools]


@router.get("/{school_id}", response_model=SchoolOut)
def get_school(school_id: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    school = ensure_school_visible(db, user, school_id)
    return school_out(school, user, headmaster_map(db, [school.id]))


@router.get("/{school_id}/hm-message", response_model=HmMessageOut)
def hm_message(school_id: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    school = ensure_school_visible(db, user, school_id)
    hm = db.scalar(select(User).where(User.school_id == school_id, User.role == Role.HEADMASTER.value,
                                      User.is_active.is_(True), User.status == S.APPROVED.value).order_by(User.id))
    return HmMessageOut(
        school_id=school.id, school_name=school.name,
        headmaster_name=f"{hm.first_name} {hm.last_name}".strip() if hm else None,
        headmaster_photo_url=school.headmaster_photo_url or (hm.photo_url if hm else None),
        message=school.headmaster_note)


@router.post("", response_model=SchoolOut, status_code=201)
def create_school(data: SchoolCreate, db: Session = Depends(get_db),
                  user: User = Depends(require_roles(Role.ADMIN, Role.MEO))):
    """An admin's school waits for the MEO's approval; a school created by the MEO is approved right away."""
    state = validate_location(db, data.district_id, data.mandal_id)
    if user.role == Role.MEO.value and not _meo_covers(user, data.district_id, data.mandal_id):
        raise HTTPException(403, "You can only create schools in your own mandal")
    school = School(state_id=state.id, created_by=user.id,
                    status=S.APPROVED.value if user.role == Role.MEO.value else S.PENDING.value,
                    **data.model_dump())
    db.add(school)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "School code already exists")
    return school_out(school, user, {})


@router.put("/{school_id}", response_model=SchoolOut)
def update_school(school_id: int, data: SchoolUpdate, db: Session = Depends(get_db),
                  user: User = Depends(require_roles(Role.ADMIN, Role.HEADMASTER, Role.MEO))):
    school = db.get(School, school_id)
    if user.role == Role.MEO.value:
        if not school or not meo_in_jurisdiction(user, school):
            raise HTTPException(403, "This school is outside your mandal")
    else:
        ensure_manage_school(user, school_id)
    if not school:
        raise HTTPException(404, "School not found")
    changes = data.model_dump(exclude_unset=True)
    if user.role == Role.HEADMASTER.value and ADMIN_ONLY_FIELDS & changes.keys():
        raise HTTPException(403, "Only an administrator or the MEO can change the name, code or location of a school")
    if "district_id" in changes or "mandal_id" in changes:
        district_id = changes.get("district_id", school.district_id)
        mandal_id = changes.get("mandal_id", school.mandal_id)
        validate_location(db, district_id, mandal_id)
        if user.role == Role.MEO.value and not _meo_covers(user, district_id, mandal_id):
            raise HTTPException(403, "You can only keep schools within your own mandal")
    for k, v in changes.items():
        setattr(school, k, v)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "School code already exists")
    return school_out(school, user, headmaster_map(db, [school.id]))


def _school_for_approval(db: Session, school_id: int, user: User) -> School:
    school = db.get(School, school_id)
    if not school:
        raise HTTPException(404, "School not found")
    if user.role == Role.MEO.value and not meo_in_jurisdiction(user, school):
        raise HTTPException(403, "This school is outside your mandal")
    return school


@router.post("/{school_id}/approve", response_model=SchoolOut)
def approve_school(school_id: int, db: Session = Depends(get_db),
                   user: User = Depends(require_roles(Role.ADMIN, Role.MEO))):
    """Once approved the school becomes visible to students and alumni."""
    school = _school_for_approval(db, school_id, user)
    school.status = S.APPROVED.value
    school.rejection_reason = None
    db.commit()
    return school_out(school, user, headmaster_map(db, [school.id]))


@router.post("/{school_id}/reject", response_model=SchoolOut)
def reject_school(school_id: int, data: RejectIn, db: Session = Depends(get_db),
                  user: User = Depends(require_roles(Role.ADMIN, Role.MEO))):
    school = _school_for_approval(db, school_id, user)
    school.status = S.REJECTED.value
    school.rejection_reason = data.reason
    db.commit()
    return school_out(school, user, headmaster_map(db, [school.id]))


@router.delete("/{school_id}", status_code=204)
def delete_school(school_id: int, db: Session = Depends(get_db), _: User = Depends(require_roles(Role.ADMIN))):
    school = db.get(School, school_id)
    if not school:
        raise HTTPException(404, "School not found")
    if db.scalar(select(User.id).where(User.school_id == school_id).limit(1)) or \
            db.scalar(select(AlumniProfile.id).where(AlumniProfile.school_id == school_id).limit(1)):
        raise HTTPException(409, "School has users or alumni; move or deactivate them first")
    db.delete(school)
    db.commit()
