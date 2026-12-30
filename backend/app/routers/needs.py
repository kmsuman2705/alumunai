from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import can_manage_school, current_user, ensure_manage_school, meo_in_jurisdiction, require_roles, resolve_school_id
from ..models import AlumniOffering, Donor, Role, School, SchoolNeed, User
from ..schemas import NeedIn, NeedOut, NeedRejectIn

router = APIRouter(prefix="/needs", tags=["needs"])

MANAGERS = (Role.ADMIN, Role.HEADMASTER, Role.MEO)


def _to_out(n: SchoolNeed, db: Session) -> NeedOut:
    out = NeedOut.model_validate(n)
    out.school_name = n.school.name if n.school else ""
    out.donor_count = db.scalar(select(func.count()).select_from(Donor).where(Donor.need_id == n.id)) or 0
    out.offering_count = db.scalar(select(func.count()).select_from(AlumniOffering).where(AlumniOffering.need_id == n.id)) or 0
    return out


@router.get("", response_model=list[NeedOut])
def list_needs(school_id: Optional[int] = None, status: Optional[str] = None,
               category: Optional[str] = None, mandal_id: Optional[int] = None,
               db: Session = Depends(get_db), user: User = Depends(current_user)):
    stmt = select(SchoolNeed).join(School, SchoolNeed.school_id == School.id)
    if school_id:
        stmt = stmt.where(SchoolNeed.school_id == school_id)
    if mandal_id:
        stmt = stmt.where(School.mandal_id == mandal_id)
    if category:
        stmt = stmt.where(SchoolNeed.category == category)

    is_meo = user.role == Role.MEO.value
    if is_meo and user.district_id:
        stmt = stmt.where(School.district_id == user.district_id)
        if user.mandal_id:
            stmt = stmt.where(School.mandal_id == user.mandal_id)

    if status:
        stmt = stmt.where(SchoolNeed.status == status)
    else:
        # If not filtering by status: normal users only see APPROVED and FULFILLED needs
        is_admin = user.role == Role.ADMIN.value
        is_school_hm = user.role == Role.HEADMASTER.value and school_id == user.school_id
        if not (is_admin or is_meo or is_school_hm):
            stmt = stmt.where(SchoolNeed.status.in_(["APPROVED", "FULFILLED"]))

    needs = db.scalars(stmt.order_by(SchoolNeed.created_at.desc()).limit(200)).all()
    return [_to_out(n, db) for n in needs]


@router.get("/{need_id}", response_model=NeedOut)
def get_need(need_id: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    need = db.get(SchoolNeed, need_id)
    if not need:
        raise HTTPException(404, "School need not found")
    return _to_out(need, db)


@router.post("", response_model=NeedOut, status_code=201)
def create_need(data: NeedIn, db: Session = Depends(get_db),
                user: User = Depends(require_roles(*MANAGERS))):
    school_id = resolve_school_id(user, data.school_id)
    school = db.get(School, school_id)
    if not school:
        raise HTTPException(400, "School not found")
    if user.role == Role.MEO.value and not meo_in_jurisdiction(user, school):
        raise HTTPException(403, "This school is outside your jurisdiction")

    # MEO / Admin created needs are approved right away; Head Master posts needs for MEO review
    initial_status = data.status if (data.status and user.role == Role.ADMIN.value) else (
        "APPROVED" if user.role in (Role.ADMIN.value, Role.MEO.value) else "PENDING_MEO"
    )

    need = SchoolNeed(
        school_id=school_id,
        title=data.title.strip(),
        category=data.category,
        description=data.description.strip(),
        target_amount=data.target_amount,
        urgency=data.urgency,
        status=initial_status,
        created_by=user.id,
    )
    db.add(need)
    db.commit()
    return _to_out(need, db)


@router.put("/{need_id}", response_model=NeedOut)
def update_need(need_id: int, data: NeedIn, db: Session = Depends(get_db),
                user: User = Depends(require_roles(*MANAGERS))):
    need = db.get(SchoolNeed, need_id)
    if not need:
        raise HTTPException(404, "School need not found")
    if user.role == Role.HEADMASTER.value:
        ensure_manage_school(user, need.school_id)
    elif user.role == Role.MEO.value and not meo_in_jurisdiction(user, need.school):
        raise HTTPException(403, "This school is outside your jurisdiction")

    need.title = data.title.strip()
    need.category = data.category
    need.description = data.description.strip()
    need.target_amount = data.target_amount
    need.urgency = data.urgency
    if data.status and (user.role in (Role.ADMIN.value, Role.MEO.value) or data.status in ("FULFILLED", "CLOSED")):
        need.status = data.status

    db.commit()
    return _to_out(need, db)


@router.delete("/{need_id}", status_code=204)
def delete_need(need_id: int, db: Session = Depends(get_db),
                user: User = Depends(require_roles(Role.HEADMASTER, Role.ADMIN))):
    need = db.get(SchoolNeed, need_id)
    if not need:
        raise HTTPException(404, "School need not found")
    ensure_manage_school(user, need.school_id)
    db.delete(need)
    db.commit()


@router.post("/{need_id}/approve", response_model=NeedOut)
def approve_need(need_id: int, db: Session = Depends(get_db),
                 user: User = Depends(require_roles(Role.MEO, Role.ADMIN))):
    need = db.get(SchoolNeed, need_id)
    if not need:
        raise HTTPException(404, "School need not found")
    if user.role == Role.MEO.value and not meo_in_jurisdiction(user, need.school):
        raise HTTPException(403, "This school is outside your jurisdiction")

    need.status = "APPROVED"
    need.rejection_reason = None
    db.commit()
    return _to_out(need, db)


@router.post("/{need_id}/reject", response_model=NeedOut)
def reject_need(need_id: int, data: NeedRejectIn, db: Session = Depends(get_db),
                user: User = Depends(require_roles(Role.MEO, Role.ADMIN))):
    need = db.get(SchoolNeed, need_id)
    if not need:
        raise HTTPException(404, "School need not found")
    if user.role == Role.MEO.value and not meo_in_jurisdiction(user, need.school):
        raise HTTPException(403, "This school is outside your jurisdiction")

    need.status = "REJECTED"
    need.rejection_reason = data.reason
    db.commit()
    return _to_out(need, db)


@router.post("/{need_id}/fulfill", response_model=NeedOut)
def fulfill_need(need_id: int, db: Session = Depends(get_db),
                 user: User = Depends(require_roles(*MANAGERS))):
    need = db.get(SchoolNeed, need_id)
    if not need:
        raise HTTPException(404, "School need not found")
    if user.role == Role.HEADMASTER.value:
        ensure_manage_school(user, need.school_id)
    elif user.role == Role.MEO.value and not meo_in_jurisdiction(user, need.school):
        raise HTTPException(403, "This school is outside your jurisdiction")

    need.status = "FULFILLED"
    db.commit()
    return _to_out(need, db)
