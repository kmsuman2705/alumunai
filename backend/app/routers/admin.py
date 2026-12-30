from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import current_user, require_roles
from ..models import (AlumniProfile, District, Event, Mandal, ProfileViewLog, RegStatus, Role, School,
                      User)
from ..schemas import AdminUserCreate, AdminUserUpdate, UserOut, ViewLogOut
from ..security import hash_password
from .alumni import view_out
from .headmasters import _ensure_school_free

router = APIRouter(tags=["admin"])
S = RegStatus


def _counts(db: Session, column, *filters) -> dict:
    rows = db.execute(select(column, func.count()).where(*filters).group_by(column)).all()
    return {k: v for k, v in rows}


@router.get("/admin/stats")
def system_stats(db: Session = Depends(get_db), _: User = Depends(require_roles(Role.ADMIN))):
    recent = db.scalars(select(User).order_by(User.created_at.desc()).limit(8)).all()
    return {
        "total_users": db.scalar(select(func.count()).select_from(User)),
        "active_users": db.scalar(select(func.count()).select_from(User).where(User.is_active.is_(True))),
        "inactive_users": db.scalar(select(func.count()).select_from(User).where(User.is_active.is_(False))),
        "users_by_role": _counts(db, User.role),
        "users_by_status": _counts(db, User.status),
        "schools": db.scalar(select(func.count()).select_from(School)),
        "pending_schools": db.scalar(select(func.count()).select_from(School).where(
            School.status == S.PENDING.value)),
        "pending_headmasters": db.scalar(select(func.count()).select_from(User).where(
            User.role == Role.HEADMASTER.value, User.status == S.PENDING.value)),
        "alumni_profiles": db.scalar(select(func.count()).select_from(AlumniProfile)),
        "events": db.scalar(select(func.count()).select_from(Event)),
        "pending_approvals": db.scalar(select(func.count()).select_from(User).where(
            User.status.in_([S.PENDING.value, S.APPROVED_BY_HEADMASTER.value]))),
        "recent_activity": [{"id": u.id, "name": f"{u.first_name} {u.last_name}".strip(), "email": u.email,
                             "role": u.role, "status": u.status, "created_at": u.created_at.isoformat()}
                            for u in recent],
    }


@router.get("/stats/district")
def district_stats(district_id: Optional[int] = None, db: Session = Depends(get_db),
                   user: User = Depends(require_roles(Role.MEO, Role.ADMIN))):
    did = user.district_id if user.role == Role.MEO.value else district_id
    if not did:
        raise HTTPException(400, "district_id is required")
    district = db.get(District, did)
    if not district:
        raise HTTPException(404, "District not found")
    school_f = [School.district_id == did]
    user_f = [School.district_id == did]
    if user.role == Role.MEO.value and user.mandal_id:
        school_f.append(School.mandal_id == user.mandal_id)
        user_f.append(School.mandal_id == user.mandal_id)

    def users(*extra):
        return db.scalar(select(func.count()).select_from(User).join(School, User.school_id == School.id)
                         .where(*user_f, *extra))

    mandal = db.get(Mandal, user.mandal_id) if user.role == Role.MEO.value and user.mandal_id else None
    return {
        "district": district.name,
        "mandal": mandal.name if mandal else None,
        "schools": db.scalar(select(func.count()).select_from(School).where(*school_f)),
        "pending_schools": db.scalar(select(func.count()).select_from(School).where(
            *school_f, School.status == S.PENDING.value)),
        "headmasters": users(User.role == Role.HEADMASTER.value, User.status == S.APPROVED.value),
        "pending_headmasters": users(User.role == Role.HEADMASTER.value, User.status == S.PENDING.value),
        "total_students": users(User.role == Role.STUDENT.value),
        "approved_students": users(User.role == Role.STUDENT.value, User.status == S.APPROVED.value),
        "pending_approvals": users(User.role.in_([Role.STUDENT.value, Role.ALUMNI.value]),
                                   User.status == S.APPROVED_BY_HEADMASTER.value),
        "alumni": users(User.role == Role.ALUMNI.value),
    }


@router.get("/stats/school")
def school_stats(db: Session = Depends(get_db), user: User = Depends(require_roles(Role.HEADMASTER))):
    sid = user.school_id
    from ..models import Facility, News, Staff
    return {
        "staff": db.scalar(select(func.count()).select_from(Staff).where(Staff.school_id == sid, Staff.is_active.is_(True))),
        "facilities": db.scalar(select(func.count()).select_from(Facility).where(Facility.school_id == sid)),
        "news": db.scalar(select(func.count()).select_from(News).where(News.school_id == sid)),
        "events": db.scalar(select(func.count()).select_from(Event).where(Event.school_id == sid)),
        "pending_approvals": db.scalar(select(func.count()).select_from(User).where(
            User.school_id == sid, User.status == S.PENDING.value, User.role.in_([Role.STUDENT.value, Role.ALUMNI.value]))),
    }


# ---------------- user management ----------------
def _validate_role_links(db: Session, role: str, school_id, district_id, mandal_id) -> None:
    if school_id and not db.get(School, school_id):
        raise HTTPException(400, "School not found")
    if role in (Role.HEADMASTER.value, Role.STUDENT.value, Role.ALUMNI.value) and not school_id:
        raise HTTPException(400, "A school is required for this role")
    if role == Role.MEO.value:
        if not district_id:
            raise HTTPException(400, "A district is required for MEO")
        if not db.get(District, district_id):
            raise HTTPException(400, "District not found")
        if not mandal_id:
            raise HTTPException(400, "A mandal is required for MEO")
        m = db.get(Mandal, mandal_id)
        if not m or m.district_id != district_id:
            raise HTTPException(400, "Mandal does not belong to the district")


@router.get("/admin/users", response_model=list[UserOut])
def list_users(role: Optional[str] = None, status: Optional[str] = None, school_id: Optional[int] = None,
               q: Optional[str] = None, sort: str = "newest", db: Session = Depends(get_db),
               _: User = Depends(require_roles(Role.ADMIN))):
    stmt = select(User)
    if role:
        stmt = stmt.where(User.role == role)
    if status:
        stmt = stmt.where(User.status == status)
    if school_id:
        stmt = stmt.where(User.school_id == school_id)
    if q:
        like = f"%{q.strip()}%"
        stmt = stmt.where(or_(User.email.ilike(like), User.first_name.ilike(like), User.last_name.ilike(like)))
    stmt = stmt.order_by(User.first_name, User.last_name) if sort == "name" else stmt.order_by(User.created_at.desc())
    return db.scalars(stmt.limit(500)).all()


@router.post("/admin/users", response_model=UserOut, status_code=201)
def create_user(data: AdminUserCreate, db: Session = Depends(get_db), _: User = Depends(require_roles(Role.ADMIN))):
    if data.role == Role.HEADMASTER.value:
        raise HTTPException(400, "Create head masters from the Head Masters section so they go through approval")
    _validate_role_links(db, data.role, data.school_id, data.district_id, data.mandal_id)
    user = User(email=data.email.lower(), password_hash=hash_password(data.password), first_name=data.first_name,
                last_name=data.last_name, phone=data.phone, role=data.role, status=S.APPROVED.value,
                school_id=data.school_id, district_id=data.district_id, mandal_id=data.mandal_id)
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "An account with this email already exists")
    return user


@router.put("/admin/users/{user_id}", response_model=UserOut)
def update_user(user_id: int, data: AdminUserUpdate, db: Session = Depends(get_db),
                admin: User = Depends(require_roles(Role.ADMIN))):
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(404, "User not found")
    changes = data.model_dump(exclude_unset=True)
    if user.id == admin.id and (changes.get("is_active") is False or
                                ("role" in changes and changes["role"] != Role.ADMIN.value)):
        raise HTTPException(400, "You cannot deactivate or demote your own account")
    merged = {"role": user.role, "school_id": user.school_id, "district_id": user.district_id,
              "mandal_id": user.mandal_id, **{k: v for k, v in changes.items() if k in
                                              ("role", "school_id", "district_id", "mandal_id")}}
    links_changed = any(k in changes and changes[k] != getattr(user, k)
                        for k in ("role", "school_id", "district_id", "mandal_id"))
    if links_changed:  # legacy accounts (e.g. an MEO without a mandal) can still be deactivated
        _validate_role_links(db, **merged)
    if merged["role"] == Role.HEADMASTER.value and (links_changed or changes.get("is_active") is True):
        _ensure_school_free(db, merged["school_id"], exclude_user_id=user.id)
    for k, v in changes.items():
        setattr(user, k, v)
    if changes.get("is_active") is True and user.status == S.REJECTED.value:
        raise HTTPException(400, "Approve the registration instead of activating a rejected account")
    db.commit()
    return user


@router.get("/admin/audit/profile-views", response_model=list[ViewLogOut])
def profile_view_audit(alumni_id: Optional[int] = None, db: Session = Depends(get_db),
                       _: User = Depends(require_roles(Role.ADMIN))):
    stmt = select(ProfileViewLog).order_by(ProfileViewLog.viewed_at.desc()).limit(500)
    if alumni_id:
        stmt = stmt.where(ProfileViewLog.alumni_id == alumni_id)
    return [view_out(v) for v in db.scalars(stmt).all()]
