from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import meo_in_jurisdiction, require_roles
from ..mailer import send_email
from ..models import AlumniProfile, RegStatus, Role, School, User
from ..schemas import RegistrationDetailOut, RejectIn, UserOut

router = APIRouter(prefix="/registrations", tags=["registrations"])
APPLICANT_ROLES = [Role.STUDENT.value, Role.ALUMNI.value]
S = RegStatus


def _check_scope(actor: User, target: User) -> None:
    """Raises 403/404 unless the actor may act on this applicant."""
    if target.role not in APPLICANT_ROLES:
        raise HTTPException(404, "Registration not found")
    if actor.role == Role.HEADMASTER.value and target.school_id != actor.school_id:
        raise HTTPException(403, "This student belongs to another school")
    if actor.role == Role.MEO.value and not meo_in_jurisdiction(actor, target.school):
        raise HTTPException(403, "This student is outside your jurisdiction")


@router.get("", response_model=list[UserOut])
def list_registrations(status: Optional[str] = None, school_id: Optional[int] = None,
                       db: Session = Depends(get_db),
                       actor: User = Depends(require_roles(Role.ADMIN, Role.MEO, Role.HEADMASTER))):
    stmt = select(User).where(User.role.in_(APPLICANT_ROLES))
    if actor.role == Role.HEADMASTER.value:
        stmt = stmt.where(User.school_id == actor.school_id)
        default = [S.PENDING.value]
    elif actor.role == Role.MEO.value:
        stmt = stmt.join(School, User.school_id == School.id).where(School.district_id == actor.district_id)
        if actor.mandal_id:
            stmt = stmt.where(School.mandal_id == actor.mandal_id)
        default = [S.APPROVED_BY_HEADMASTER.value]
    else:
        default = [S.PENDING.value, S.APPROVED_BY_HEADMASTER.value]
    if school_id:
        stmt = stmt.where(User.school_id == school_id)
    if status == "ALL":
        pass
    elif status:
        if status not in {s.value for s in S}:
            raise HTTPException(400, "Unknown status")
        stmt = stmt.where(User.status == status)
    else:
        stmt = stmt.where(User.status.in_(default))
    return db.scalars(stmt.order_by(User.created_at.desc()).limit(500)).all()


@router.get("/{user_id}", response_model=RegistrationDetailOut)
def registration_detail(user_id: int, db: Session = Depends(get_db),
                        actor: User = Depends(require_roles(Role.ADMIN, Role.MEO, Role.HEADMASTER))):
    """Applicant profile (batch details) so the approver can verify it before deciding."""
    target = db.get(User, user_id)
    if not target:
        raise HTTPException(404, "Registration not found")
    _check_scope(actor, target)
    out = RegistrationDetailOut.model_validate(target)
    p = db.scalar(select(AlumniProfile).where(AlumniProfile.user_id == target.id))
    if p:
        for k in ("class_studied", "batch_year", "occupation", "company", "contact_email", "connect_reason"):
            setattr(out, k, getattr(p, k))
    return out


@router.post("/{user_id}/approve", response_model=UserOut)
def approve(user_id: int, db: Session = Depends(get_db),
            actor: User = Depends(require_roles(Role.ADMIN, Role.MEO, Role.HEADMASTER))):
    target = db.get(User, user_id)
    if not target:
        raise HTTPException(404, "Registration not found")
    _check_scope(actor, target)
    if actor.role == Role.HEADMASTER.value:
        if target.status != S.PENDING.value:
            raise HTTPException(409, "Only pending registrations can be approved by a headmaster")
        target.status = S.APPROVED_BY_HEADMASTER.value
    elif actor.role == Role.MEO.value:
        if target.status != S.APPROVED_BY_HEADMASTER.value:
            raise HTTPException(409, "Registration must be approved by the headmaster first")
        target.status = S.APPROVED.value
    else:
        if target.status == S.APPROVED.value:
            raise HTTPException(409, "Registration is already approved")
        target.status = S.APPROVED.value
    target.is_active = target.status == S.APPROVED.value or target.is_active
    target.rejection_reason = None
    db.commit()
    if target.status == S.APPROVED.value:
        send_email(target.email, "Your School Alumni Portal registration is approved",
                   f"Hello {target.first_name},\n\nYour registration has been approved. You can now log in.")
    return target


@router.post("/{user_id}/reject", response_model=UserOut)
def reject(user_id: int, data: RejectIn, db: Session = Depends(get_db),
           actor: User = Depends(require_roles(Role.ADMIN, Role.MEO, Role.HEADMASTER))):
    target = db.get(User, user_id)
    if not target:
        raise HTTPException(404, "Registration not found")
    _check_scope(actor, target)
    reason = (data.reason or "").strip() or None
    if actor.role == Role.MEO.value:
        if target.status != S.APPROVED_BY_HEADMASTER.value:
            raise HTTPException(409, "Only headmaster-approved registrations can be reviewed by the MEO")
        target.status = S.PENDING.value  # sent back to the headmaster for reconsideration
        target.rejection_reason = reason
    else:
        if actor.role == Role.HEADMASTER.value and target.status != S.PENDING.value:
            raise HTTPException(409, "Only pending registrations can be rejected by a headmaster")
        target.status = S.REJECTED.value
        target.is_active = False
        target.rejection_reason = reason
        send_email(target.email, "Your School Alumni Portal registration was rejected",
                   f"Hello {target.first_name},\n\nYour registration was rejected. Reason: {reason or 'not given'}.")
    db.commit()
    return target
