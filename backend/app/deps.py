from typing import Optional

from fastapi import Depends, HTTPException, Request
from sqlalchemy import and_, or_
from sqlalchemy.orm import Session

from .database import get_db
from .models import RegStatus, Role, School, User
from .security import COOKIE_NAME, decode_access_token


def _token_from(request: Request) -> Optional[str]:
    token = request.cookies.get(COOKIE_NAME)
    if token:
        return token
    auth = request.headers.get("authorization", "")
    if auth.lower().startswith("bearer "):
        return auth[7:].strip()
    return None


def current_user(request: Request, db: Session = Depends(get_db)) -> User:
    token = _token_from(request)
    user_id = decode_access_token(token) if token else None
    user = db.get(User, user_id) if user_id else None
    if not user:
        raise HTTPException(401, "Not authenticated")
    if not user.is_active or user.status != RegStatus.APPROVED.value:
        raise HTTPException(403, "Account is not active")
    return user


def optional_user(request: Request, db: Session = Depends(get_db)) -> Optional[User]:
    """The signed-in user, or None for anonymous visitors (e.g. the registration form)."""
    token = _token_from(request)
    user_id = decode_access_token(token) if token else None
    user = db.get(User, user_id) if user_id else None
    if user and user.is_active and user.status == RegStatus.APPROVED.value:
        return user
    return None


def require_roles(*roles: Role):
    allowed = {r.value for r in roles}

    def checker(user: User = Depends(current_user)) -> User:
        if user.role not in allowed:
            raise HTTPException(403, "You do not have permission to perform this action")
        return user

    return checker


def can_manage_school(user: User, school_id: int) -> bool:
    if user.role == Role.ADMIN.value:
        return True
    return user.role == Role.HEADMASTER.value and user.school_id == school_id


def ensure_manage_school(user: User, school_id: int) -> None:
    if not can_manage_school(user, school_id):
        raise HTTPException(403, "You can only manage your own school")


def meo_in_jurisdiction(meo: User, school: Optional[School]) -> bool:
    """A MEO covers every school of his mandal (all schools of the district if no mandal is set)."""
    if not school or not meo.district_id or school.district_id != meo.district_id:
        return False
    return meo.mandal_id is None or school.mandal_id == meo.mandal_id


def school_visible_to(user: Optional[User], school: School) -> bool:
    """Schools are shown to students, alumni and the public only once approved."""
    if school.status == RegStatus.APPROVED.value:
        return True
    if user is None:
        return False
    if user.role == Role.ADMIN.value:
        return True
    if user.role == Role.MEO.value:
        return meo_in_jurisdiction(user, school)
    return user.role == Role.HEADMASTER.value and user.school_id == school.id


def school_visibility_filter(user: Optional[User]):
    """SQL condition equivalent of school_visible_to(), for list queries."""
    approved = School.status == RegStatus.APPROVED.value
    if user is None:
        return approved
    if user.role == Role.ADMIN.value:
        return School.id.is_not(None)
    if user.role == Role.MEO.value:
        own = School.district_id == user.district_id
        if user.mandal_id:
            own = and_(own, School.mandal_id == user.mandal_id)
        return or_(approved, own)
    if user.role == Role.HEADMASTER.value and user.school_id:
        return or_(approved, School.id == user.school_id)
    return approved


def ensure_school_visible(db: Session, user: Optional[User], school_id: int) -> School:
    school = db.get(School, school_id)
    if not school or not school_visible_to(user, school):
        raise HTTPException(404, "School not found")
    return school


def resolve_school_id(user: User, requested: Optional[int]) -> int:
    """Headmasters always act on their own school; admins must name the school."""
    if user.role == Role.HEADMASTER.value:
        if not user.school_id:
            raise HTTPException(400, "Headmaster account has no school assigned")
        return user.school_id
    if requested is None:
        raise HTTPException(400, "school_id is required")
    return requested
