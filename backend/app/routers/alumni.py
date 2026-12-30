from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import current_user, require_roles
from ..models import AlumniProfile, ContactRequest, ProfileViewLog, RegStatus, Role, School, User, utcnow
from ..schemas import (AlumniIn, AlumniOut, ContactRequestIn, ContactRequestOut, ContactRespondIn,
                       ViewLogOut)

router = APIRouter(tags=["alumni"])
MEMBERS = (Role.STUDENT, Role.ALUMNI)


def _name(u: User) -> str:
    return f"{u.first_name} {u.last_name}".strip()


def _out(db: Session, p: AlumniProfile, viewer: User) -> AlumniOut:
    req = db.scalar(select(ContactRequest).where(ContactRequest.alumni_id == p.id,
                                                 ContactRequest.requester_id == viewer.id)
                    .order_by(ContactRequest.id.desc()))
    is_me = p.user_id == viewer.id
    visible = is_me or viewer.role == Role.ADMIN.value or p.show_contact_details or \
        (req is not None and req.status == "APPROVED")
    return AlumniOut(
        id=p.id, user_id=p.user_id, name=_name(p.user), photo_url=p.user.photo_url,
        school_id=p.school_id, school_name=p.school.name, batch_year=p.batch_year,
        class_studied=p.class_studied, occupation=p.occupation, company=p.company, location=p.location,
        bio=p.bio, linkedin_url=p.linkedin_url, show_contact_details=p.show_contact_details,
        allow_contact_requests=p.allow_contact_requests, connect_reason=p.connect_reason if is_me else None,
        contact_email=(p.contact_email or p.user.email) if visible else None,
        contact_phone=p.user.phone if visible else None,
        contact_visible=visible, my_request_status=req.status if req else None, is_me=is_me)


def _my_profile(db: Session, user: User) -> Optional[AlumniProfile]:
    return db.scalar(select(AlumniProfile).where(AlumniProfile.user_id == user.id))


@router.get("/alumni", response_model=list[AlumniOut])
def directory(school_id: Optional[int] = None, batch_year: Optional[int] = None, q: Optional[str] = None,
              db: Session = Depends(get_db), user: User = Depends(current_user)):
    # Applicants still waiting for approval are not listed
    stmt = select(AlumniProfile).join(User, AlumniProfile.user_id == User.id).where(
        User.is_active.is_(True), User.status == RegStatus.APPROVED.value)
    if school_id:
        stmt = stmt.where(AlumniProfile.school_id == school_id)
    if batch_year:
        stmt = stmt.where(AlumniProfile.batch_year == batch_year)
    if q:
        like = f"%{q.strip()}%"
        stmt = stmt.where(or_(User.first_name.ilike(like), User.last_name.ilike(like),
                              AlumniProfile.occupation.ilike(like), AlumniProfile.company.ilike(like)))
    profiles = db.scalars(stmt.order_by(AlumniProfile.batch_year.desc(), User.first_name).limit(500)).all()
    return [_out(db, p, user) for p in profiles]


@router.get("/alumni/me", response_model=Optional[AlumniOut])
def my_alumni_profile(db: Session = Depends(get_db), user: User = Depends(require_roles(*MEMBERS))):
    p = _my_profile(db, user)
    return _out(db, p, user) if p else None


@router.put("/alumni/me", response_model=AlumniOut)
def save_my_alumni_profile(data: AlumniIn, db: Session = Depends(get_db),
                           user: User = Depends(require_roles(*MEMBERS))):
    school_id = data.school_id or user.school_id
    if not school_id or not db.get(School, school_id):
        raise HTTPException(400, "A valid school is required")
    p = _my_profile(db, user)
    if not p:
        p = AlumniProfile(user_id=user.id, school_id=school_id)
        db.add(p)
    for k, v in data.model_dump(exclude={"school_id"}).items():
        setattr(p, k, v)
    p.school_id = school_id
    db.commit()
    db.refresh(p)
    return _out(db, p, user)


@router.get("/alumni/me/views", response_model=list[ViewLogOut])
def my_profile_views(db: Session = Depends(get_db), user: User = Depends(require_roles(*MEMBERS))):
    p = _my_profile(db, user)
    if not p:
        return []
    logs = db.scalars(select(ProfileViewLog).where(ProfileViewLog.alumni_id == p.id)
                      .order_by(ProfileViewLog.viewed_at.desc()).limit(200)).all()
    return [view_out(v) for v in logs]


def view_out(v: ProfileViewLog) -> ViewLogOut:
    return ViewLogOut(id=v.id, alumni_id=v.alumni_id, alumni_name=_name(v.alumni.user), viewer_id=v.viewer_id,
                      viewer_name=_name(v.viewer), viewer_role=v.viewer.role, viewed_at=v.viewed_at)


@router.get("/alumni/{alumni_id}", response_model=AlumniOut)
def alumni_detail(alumni_id: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    p = db.get(AlumniProfile, alumni_id)
    if not p or not p.user.is_active or p.user.status != RegStatus.APPROVED.value:
        raise HTTPException(404, "Alumni profile not found")
    if p.user_id != user.id:  # audit trail: every view of someone else's profile is logged
        db.add(ProfileViewLog(alumni_id=p.id, viewer_id=user.id))
        db.commit()
    return _out(db, p, user)


# ---------- contact requests ----------
def _req_out(r: ContactRequest) -> ContactRequestOut:
    return ContactRequestOut(id=r.id, alumni_id=r.alumni_id, requester_name=_name(r.requester),
                             alumni_name=_name(r.alumni.user), message=r.message, status=r.status,
                             created_at=r.created_at, responded_at=r.responded_at)


@router.post("/alumni/{alumni_id}/contact-requests", response_model=ContactRequestOut, status_code=201)
def request_contact(alumni_id: int, data: ContactRequestIn, db: Session = Depends(get_db),
                    user: User = Depends(require_roles(*MEMBERS))):
    p = db.get(AlumniProfile, alumni_id)
    if not p or not p.user.is_active or p.user.status != RegStatus.APPROVED.value:
        raise HTTPException(404, "Alumni profile not found")
    if p.user_id == user.id:
        raise HTTPException(400, "You cannot send a request to yourself")
    if not p.allow_contact_requests:
        raise HTTPException(403, "This alumnus does not accept contact requests")
    if db.scalar(select(ContactRequest.id).where(ContactRequest.alumni_id == alumni_id,
                                                 ContactRequest.requester_id == user.id,
                                                 ContactRequest.status.in_(["PENDING", "APPROVED"]))):
        raise HTTPException(409, "You already have an open or approved request")
    r = ContactRequest(requester_id=user.id, alumni_id=alumni_id, message=data.message.strip())
    db.add(r)
    db.commit()
    return _req_out(r)


@router.get("/contact-requests/outgoing", response_model=list[ContactRequestOut])
def outgoing(db: Session = Depends(get_db), user: User = Depends(current_user)):
    rows = db.scalars(select(ContactRequest).where(ContactRequest.requester_id == user.id)
                      .order_by(ContactRequest.created_at.desc())).all()
    return [_req_out(r) for r in rows]


@router.get("/contact-requests/incoming", response_model=list[ContactRequestOut])
def incoming(db: Session = Depends(get_db), user: User = Depends(current_user)):
    p = _my_profile(db, user)
    if not p:
        return []
    rows = db.scalars(select(ContactRequest).where(ContactRequest.alumni_id == p.id)
                      .order_by(ContactRequest.created_at.desc())).all()
    return [_req_out(r) for r in rows]


@router.post("/contact-requests/{request_id}/respond", response_model=ContactRequestOut)
def respond(request_id: int, data: ContactRespondIn, db: Session = Depends(get_db),
            user: User = Depends(current_user)):
    r = db.get(ContactRequest, request_id)
    if not r or r.alumni.user_id != user.id:
        raise HTTPException(404, "Request not found")
    if r.status != "PENDING":
        raise HTTPException(409, "Request has already been answered")
    r.status = "APPROVED" if data.approve else "DENIED"
    r.responded_at = utcnow()
    db.commit()
    return _req_out(r)
