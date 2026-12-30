from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import current_user, ensure_manage_school, require_roles
from ..models import AlumniOffering, Role, School, SchoolNeed, User, utcnow
from ..schemas import OfferingIn, OfferingOut, OfferingReviewIn

router = APIRouter(prefix="/offerings", tags=["offerings"])

MANAGERS = (Role.ADMIN, Role.HEADMASTER)
APPLICANTS = (Role.ALUMNI, Role.STUDENT, Role.HEADMASTER, Role.ADMIN)


def _to_out(o: AlumniOffering) -> OfferingOut:
    out = OfferingOut.model_validate(o)
    out.user_name = f"{o.user.first_name} {o.user.last_name}".strip() if o.user else ""
    out.user_email = o.user.email if o.user else ""
    out.user_phone = o.user.phone if o.user else None
    out.school_name = o.school.name if o.school else ""
    out.need_title = o.need.title if o.need else None
    return out


@router.get("", response_model=list[OfferingOut])
def list_offerings(school_id: Optional[int] = None, status: Optional[str] = None,
                   offering_type: Optional[str] = None, need_id: Optional[int] = None,
                   db: Session = Depends(get_db), user: User = Depends(current_user)):
    stmt = select(AlumniOffering).join(School, AlumniOffering.school_id == School.id)
    if school_id:
        stmt = stmt.where(AlumniOffering.school_id == school_id)
    if need_id:
        stmt = stmt.where(AlumniOffering.need_id == need_id)
    if offering_type:
        stmt = stmt.where(AlumniOffering.offering_type == offering_type)

    if status:
        stmt = stmt.where(AlumniOffering.status == status)
    else:
        # Default: normal members only see APPROVED and COMPLETED offerings
        is_admin = user.role == Role.ADMIN.value
        is_meo = user.role == Role.MEO.value
        is_school_hm = user.role == Role.HEADMASTER.value and school_id == user.school_id
        if not (is_admin or is_meo or is_school_hm):
            stmt = stmt.where(AlumniOffering.status.in_(["APPROVED", "COMPLETED"]))

    offerings = db.scalars(stmt.order_by(AlumniOffering.created_at.desc()).limit(200)).all()
    return [_to_out(o) for o in offerings]


@router.get("/mine", response_model=list[OfferingOut])
def my_offerings(db: Session = Depends(get_db), user: User = Depends(current_user)):
    stmt = select(AlumniOffering).where(AlumniOffering.user_id == user.id).order_by(AlumniOffering.created_at.desc())
    return [_to_out(o) for o in db.scalars(stmt).all()]


@router.get("/{offering_id}", response_model=OfferingOut)
def get_offering(offering_id: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    offering = db.get(AlumniOffering, offering_id)
    if not offering:
        raise HTTPException(404, "Service offering not found")
    return _to_out(offering)


@router.post("", response_model=OfferingOut, status_code=201)
def create_offering(data: OfferingIn, db: Session = Depends(get_db),
                    user: User = Depends(require_roles(*APPLICANTS))):
    if not data.disclaimer_signed or not data.disclaimer_signature_name or not data.disclaimer_signature_name.strip():
        raise HTTPException(400, "You must read and digitally sign the Mentor Safety & Security Disclaimer before submitting an offering")

    school = db.get(School, data.school_id)
    if not school:
        raise HTTPException(400, "School not found")

    if data.need_id:
        need = db.get(SchoolNeed, data.need_id)
        if not need or need.school_id != data.school_id:
            raise HTTPException(400, "Selected need does not belong to this school")

    offering = AlumniOffering(
        user_id=user.id,
        school_id=data.school_id,
        need_id=data.need_id,
        offering_type=data.offering_type,
        title=data.title.strip(),
        description=data.description.strip(),
        session_type=data.session_type,
        target_audience=data.target_audience.strip() if data.target_audience else None,
        availability=data.availability.strip(),
        mentoring_plan=data.mentoring_plan.strip() if data.mentoring_plan else None,
        duration_hours=data.duration_hours.strip() if data.duration_hours else None,
        status="PENDING_REVIEW",
        disclaimer_signed=True,
        disclaimer_signed_at=utcnow(),
        disclaimer_signature_name=data.disclaimer_signature_name.strip(),
    )
    db.add(offering)
    db.commit()
    return _to_out(offering)


@router.post("/{offering_id}/approve", response_model=OfferingOut)
def approve_offering(offering_id: int, data: OfferingReviewIn, db: Session = Depends(get_db),
                     user: User = Depends(require_roles(*MANAGERS))):
    offering = db.get(AlumniOffering, offering_id)
    if not offering:
        raise HTTPException(404, "Service offering not found")
    ensure_manage_school(user, offering.school_id)

    offering.status = "APPROVED"
    offering.hm_notes = data.hm_notes.strip() if data.hm_notes else None
    offering.rejection_reason = None
    db.commit()
    return _to_out(offering)


@router.post("/{offering_id}/reject", response_model=OfferingOut)
def reject_offering(offering_id: int, data: OfferingReviewIn, db: Session = Depends(get_db),
                    user: User = Depends(require_roles(*MANAGERS))):
    offering = db.get(AlumniOffering, offering_id)
    if not offering:
        raise HTTPException(404, "Service offering not found")
    ensure_manage_school(user, offering.school_id)

    offering.status = "REJECTED"
    offering.rejection_reason = data.rejection_reason.strip() if data.rejection_reason else "Offering could not be accommodated at this time"
    db.commit()
    return _to_out(offering)


@router.post("/{offering_id}/complete", response_model=OfferingOut)
def complete_offering(offering_id: int, db: Session = Depends(get_db),
                      user: User = Depends(current_user)):
    offering = db.get(AlumniOffering, offering_id)
    if not offering:
        raise HTTPException(404, "Service offering not found")

    is_manager = user.role == Role.ADMIN.value or (user.role == Role.HEADMASTER.value and user.school_id == offering.school_id)
    is_author = offering.user_id == user.id
    if not (is_manager or is_author):
        raise HTTPException(403, "You do not have permission to mark this offering as completed")

    offering.status = "COMPLETED"
    db.commit()
    return _to_out(offering)
