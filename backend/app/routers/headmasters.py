"""Head masters: created by an admin or the MEO, mapped to exactly one school, approved by the MEO."""
from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import meo_in_jurisdiction, require_roles
from ..models import RegStatus, Role, School, User
from ..schemas import HeadmasterCreate, HeadmasterOut, HeadmasterUpdate, RejectIn
from ..security import hash_password

router = APIRouter(prefix="/headmasters", tags=["headmasters"])
OFFICIALS = (Role.ADMIN, Role.MEO)
S = RegStatus
LIVE = [S.PENDING.value, S.APPROVED.value]


def _out(u: User) -> HeadmasterOut:
    out = HeadmasterOut.model_validate(u)
    if u.school:
        out.mandal_name = u.school.mandal_name
        out.district_name = u.school.district_name
    return out


def _check_dates(joining: Optional[date], service: Optional[date]) -> None:
    if joining and service and service > joining:
        raise HTTPException(400, "Date of joining service cannot be after the date of joining this school")


def _ensure_school_free(db: Session, school_id: int, exclude_user_id: Optional[int] = None) -> None:
    """A school has one head master: refuse a second active one."""
    stmt = select(User).where(User.role == Role.HEADMASTER.value, User.school_id == school_id,
                              User.is_active.is_(True), User.status.in_(LIVE))
    if exclude_user_id:
        stmt = stmt.where(User.id != exclude_user_id)
    other = db.scalars(stmt).first()
    if other:
        raise HTTPException(409, f"This school already has a head master ({other.first_name} {other.last_name}). "
                                 "Deactivate or reject him first")


def _school_in_scope(db: Session, actor: User, school_id: int) -> School:
    school = db.get(School, school_id)
    if not school:
        raise HTTPException(400, "School not found")
    if actor.role == Role.MEO.value and not meo_in_jurisdiction(actor, school):
        raise HTTPException(403, "This school is outside your mandal")
    return school


def _get_hm(db: Session, user_id: int, actor: User) -> User:
    hm = db.get(User, user_id)
    if not hm or hm.role != Role.HEADMASTER.value:
        raise HTTPException(404, "Head master not found")
    if actor.role == Role.MEO.value and not meo_in_jurisdiction(actor, hm.school):
        raise HTTPException(403, "This head master is outside your mandal")
    return hm


@router.get("", response_model=list[HeadmasterOut])
def list_headmasters(status: Optional[str] = None, school_id: Optional[int] = None, mandal_id: Optional[int] = None,
                     q: Optional[str] = None, db: Session = Depends(get_db),
                     actor: User = Depends(require_roles(*OFFICIALS))):
    stmt = select(User).join(School, User.school_id == School.id).where(User.role == Role.HEADMASTER.value)
    if actor.role == Role.MEO.value:
        stmt = stmt.where(School.district_id == actor.district_id)
        if actor.mandal_id:
            stmt = stmt.where(School.mandal_id == actor.mandal_id)
    if mandal_id:
        stmt = stmt.where(School.mandal_id == mandal_id)
    if school_id:
        stmt = stmt.where(User.school_id == school_id)
    if status:
        if status not in {s.value for s in S}:
            raise HTTPException(400, "Unknown status")
        stmt = stmt.where(User.status == status)
    if q:
        like = f"%{q.strip()}%"
        stmt = stmt.where(or_(User.email.ilike(like), User.first_name.ilike(like), User.last_name.ilike(like),
                              School.name.ilike(like)))
    return [_out(u) for u in db.scalars(stmt.order_by(User.created_at.desc()).limit(500)).all()]


@router.post("", response_model=HeadmasterOut, status_code=201)
def create_headmaster(data: HeadmasterCreate, db: Session = Depends(get_db),
                      actor: User = Depends(require_roles(*OFFICIALS))):
    """Creates the head master and maps him to the school. A head master created by an admin must be approved
    by the MEO before he can sign in; one created by the MEO is approved straight away."""
    _school_in_scope(db, actor, data.school_id)
    _check_dates(data.joining_date, data.service_date)
    _ensure_school_free(db, data.school_id)
    hm = User(email=data.email.lower(), password_hash=hash_password(data.password), first_name=data.first_name.strip(),
              last_name=data.last_name.strip(), phone=data.phone, role=Role.HEADMASTER.value,
              status=S.APPROVED.value if actor.role == Role.MEO.value else S.PENDING.value,
              school_id=data.school_id, joining_date=data.joining_date, service_date=data.service_date)
    db.add(hm)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "An account with this email already exists")
    return _out(hm)


@router.put("/{user_id}", response_model=HeadmasterOut)
def update_headmaster(user_id: int, data: HeadmasterUpdate, db: Session = Depends(get_db),
                      actor: User = Depends(require_roles(*OFFICIALS))):
    hm = _get_hm(db, user_id, actor)
    changes = data.model_dump(exclude_unset=True)
    _check_dates(changes.get("joining_date", hm.joining_date), changes.get("service_date", hm.service_date))
    new_school = changes.get("school_id") or hm.school_id
    moving = new_school != hm.school_id
    if moving:
        _school_in_scope(db, actor, new_school)
    activating = changes.get("is_active") is True and not hm.is_active
    if activating and hm.status == S.REJECTED.value:
        raise HTTPException(400, "Approve the head master instead of activating a rejected account")
    if (moving and hm.is_active and hm.status in LIVE) or activating:
        _ensure_school_free(db, new_school, exclude_user_id=hm.id)
    changes["school_id"] = new_school
    for k, v in changes.items():
        setattr(hm, k, v)
    db.commit()
    return _out(hm)


@router.post("/{user_id}/approve", response_model=HeadmasterOut)
def approve_headmaster(user_id: int, db: Session = Depends(get_db), actor: User = Depends(require_roles(*OFFICIALS))):
    hm = _get_hm(db, user_id, actor)
    _ensure_school_free(db, hm.school_id, exclude_user_id=hm.id)
    hm.status = S.APPROVED.value
    hm.is_active = True
    hm.rejection_reason = None
    db.commit()
    return _out(hm)


@router.post("/{user_id}/reject", response_model=HeadmasterOut)
def reject_headmaster(user_id: int, data: RejectIn, db: Session = Depends(get_db),
                      actor: User = Depends(require_roles(*OFFICIALS))):
    hm = _get_hm(db, user_id, actor)
    hm.status = S.REJECTED.value
    hm.is_active = False
    hm.rejection_reason = data.reason
    db.commit()
    return _out(hm)
