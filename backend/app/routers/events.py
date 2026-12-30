from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import current_user, ensure_manage_school, ensure_school_visible, require_roles, resolve_school_id
from ..mailer import send_email
from ..models import Event, EventRegistration, Role, School, User, utcnow
from ..schemas import AttendanceIn, EventIn, EventOut, EventRegOut

router = APIRouter(prefix="/events", tags=["events"])
MANAGERS = (Role.ADMIN, Role.HEADMASTER)


def _out(db: Session, event: Event, user: User) -> EventOut:
    count = db.scalar(select(func.count()).select_from(EventRegistration).where(EventRegistration.event_id == event.id))
    mine = db.scalar(select(EventRegistration.id).where(EventRegistration.event_id == event.id,
                                                        EventRegistration.user_id == user.id))
    out = EventOut.model_validate(event)
    out.registration_count = count or 0
    out.is_registered = mine is not None
    return out


def _get(db: Session, event_id: int) -> Event:
    event = db.get(Event, event_id)
    if not event:
        raise HTTPException(404, "Event not found")
    return event


@router.get("", response_model=list[EventOut])
def list_events(school_id: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    ensure_school_visible(db, user, school_id)
    events = db.scalars(select(Event).where(Event.school_id == school_id).order_by(Event.event_date.desc())).all()
    return [_out(db, e, user) for e in events]


@router.get("/mine", response_model=list[EventOut])
def my_events(db: Session = Depends(get_db), user: User = Depends(current_user)):
    events = db.scalars(select(Event).join(EventRegistration).where(EventRegistration.user_id == user.id)
                        .order_by(Event.event_date.desc())).all()
    return [_out(db, e, user) for e in events]


@router.post("", response_model=EventOut, status_code=201)
def create_event(data: EventIn, db: Session = Depends(get_db), user: User = Depends(require_roles(*MANAGERS))):
    school_id = resolve_school_id(user, data.school_id)
    if not db.get(School, school_id):
        raise HTTPException(400, "School not found")
    event = Event(school_id=school_id, created_by=user.id, **data.model_dump(exclude={"school_id"}))
    db.add(event)
    db.commit()
    return _out(db, event, user)


@router.put("/{event_id}", response_model=EventOut)
def update_event(event_id: int, data: EventIn, db: Session = Depends(get_db),
                 user: User = Depends(require_roles(*MANAGERS))):
    event = _get(db, event_id)
    ensure_manage_school(user, event.school_id)
    for k, v in data.model_dump(exclude={"school_id"}).items():
        setattr(event, k, v)
    db.commit()
    return _out(db, event, user)


@router.delete("/{event_id}", status_code=204)
def delete_event(event_id: int, db: Session = Depends(get_db), user: User = Depends(require_roles(*MANAGERS))):
    event = _get(db, event_id)
    ensure_manage_school(user, event.school_id)
    db.delete(event)
    db.commit()


@router.post("/{event_id}/register", response_model=EventOut)
def register(event_id: int, db: Session = Depends(get_db),
             user: User = Depends(require_roles(Role.STUDENT, Role.ALUMNI))):
    event = _get(db, event_id)
    if event.registration_deadline and event.registration_deadline < utcnow():
        raise HTTPException(400, "Registration deadline has passed")
    if db.scalar(select(EventRegistration.id).where(EventRegistration.event_id == event_id,
                                                    EventRegistration.user_id == user.id)):
        raise HTTPException(409, "You are already registered for this event")
    count = db.scalar(select(func.count()).select_from(EventRegistration).where(EventRegistration.event_id == event_id))
    if event.registration_limit and count >= event.registration_limit:
        raise HTTPException(400, "Registration limit reached")
    db.add(EventRegistration(event_id=event_id, user_id=user.id))
    db.commit()
    send_email(user.email, f"Registration confirmed: {event.title}",
               f"Hello {user.first_name},\n\nYou are registered for '{event.title}' on "
               f"{event.event_date:%d %b %Y %H:%M} at {event.venue or 'the school'}.")
    return _out(db, event, user)


@router.delete("/{event_id}/register", response_model=EventOut)
def unregister(event_id: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    event = _get(db, event_id)
    reg = db.scalar(select(EventRegistration).where(EventRegistration.event_id == event_id,
                                                    EventRegistration.user_id == user.id))
    if not reg:
        raise HTTPException(404, "You are not registered for this event")
    db.delete(reg)
    db.commit()
    return _out(db, event, user)


@router.get("/{event_id}/registrations", response_model=list[EventRegOut])
def registrations(event_id: int, db: Session = Depends(get_db), user: User = Depends(require_roles(*MANAGERS))):
    event = _get(db, event_id)
    ensure_manage_school(user, event.school_id)
    return [EventRegOut(id=r.id, user_id=r.user_id, name=f"{r.user.first_name} {r.user.last_name}".strip(),
                        email=r.user.email, attended=r.attended, created_at=r.created_at)
            for r in sorted(event.registrations, key=lambda r: r.created_at)]


@router.patch("/{event_id}/registrations/{reg_id}", response_model=EventRegOut)
def mark_attendance(event_id: int, reg_id: int, data: AttendanceIn, db: Session = Depends(get_db),
                    user: User = Depends(require_roles(*MANAGERS))):
    event = _get(db, event_id)
    ensure_manage_school(user, event.school_id)
    reg = db.get(EventRegistration, reg_id)
    if not reg or reg.event_id != event_id:
        raise HTTPException(404, "Registration not found")
    reg.attended = data.attended
    db.commit()
    return EventRegOut(id=reg.id, user_id=reg.user_id, name=f"{reg.user.first_name} {reg.user.last_name}".strip(),
                       email=reg.user.email, attended=reg.attended, created_at=reg.created_at)
