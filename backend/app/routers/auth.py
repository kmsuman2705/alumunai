import logging
from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..config import get_settings
from ..database import get_db
from ..deps import current_user
from ..mailer import send_email
from ..models import AlumniProfile, PasswordResetToken, RegStatus, Role, School, User, utcnow
from ..schemas import (ChangePasswordIn, ForgotIn, GoogleIn, LoginIn, RegisterIn, ResetIn,
                       UserOut)
from ..security import (COOKIE_NAME, REFRESH_COOKIE_NAME, REFRESH_COOKIE_PATH, create_access_token,
                        create_refresh_token, decode_refresh_token, hash_password, hash_reset_token,
                        new_reset_token, verify_password)

router = APIRouter(prefix="/auth", tags=["auth"])
settings = get_settings()
logger = logging.getLogger("auth")

# Used to keep login timing similar whether or not the e-mail exists
_DUMMY_HASH = hash_password("not-a-real-password-1")


def _set_access_cookie(response: Response, user: User) -> None:
    response.set_cookie(
        COOKIE_NAME, create_access_token(user.id),
        max_age=settings.access_token_minutes * 60,
        httponly=True, secure=not settings.is_local, samesite="lax", path="/",
    )


def _set_session(response: Response, user: User) -> None:
    _set_access_cookie(response, user)
    # Long-lived cookie, sent only to the refresh endpoint. Stateless, so it cannot be revoked individually:
    # deactivating or un-approving the user is what stops refreshing (checked in /auth/refresh).
    response.set_cookie(
        REFRESH_COOKIE_NAME, create_refresh_token(user.id),
        max_age=settings.refresh_token_days * 86400,
        httponly=True, secure=not settings.is_local, samesite="strict", path=REFRESH_COOKIE_PATH,
    )


def _check_can_login(user: User) -> None:
    if user.status == RegStatus.PENDING.value or user.status == RegStatus.APPROVED_BY_HEADMASTER.value:
        raise HTTPException(403, "Your registration is still awaiting approval")
    if user.status == RegStatus.REJECTED.value:
        raise HTTPException(403, "Your registration was rejected. Please contact your school headmaster")
    if not user.is_active:
        raise HTTPException(403, "Your account is deactivated. Please contact the administrator")


def _add_batch_profile(db: Session, user: User, data) -> None:
    """Stores the batch details given at registration so approvers can verify them."""
    db.add(AlumniProfile(
        user_id=user.id, school_id=user.school_id, batch_year=data.batch_year,
        class_studied=data.class_studied.strip(), occupation=(data.occupation or "").strip() or None,
        company=(data.company or "").strip() or None, contact_email=data.contact_email,
        connect_reason=(data.connect_reason or "").strip() or None))


@router.get("/config")
def public_config():
    return {"google_client_id": settings.google_client_id}


@router.post("/register", response_model=UserOut, status_code=201)
def register(data: RegisterIn, db: Session = Depends(get_db)):
    email = data.email.lower()
    if db.scalar(select(User).where(User.email == email)):
        raise HTTPException(409, "An account with this email already exists")
    if not db.get(School, data.school_id):
        raise HTTPException(400, "Selected school does not exist")
    user = User(email=email, password_hash=hash_password(data.password),
                first_name=data.first_name.strip(), last_name=data.last_name.strip(),
                phone=data.phone, role=data.role, status=RegStatus.PENDING.value,
                school_id=data.school_id)
    db.add(user)
    db.flush()
    _add_batch_profile(db, user, data)
    db.commit()
    db.refresh(user)
    logger.info("User registered", extra={"user_id": user.id})
    return user


@router.post("/login", response_model=UserOut)
def login(data: LoginIn, response: Response, request: Request, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == data.email.lower()))
    ok = verify_password(data.password, user.password_hash if user else _DUMMY_HASH)
    if not user or not ok:
        logger.warning("Failed login", extra={"client": request.client.host if request.client else None})
        raise HTTPException(401, "Invalid email or password")
    _check_can_login(user)
    _set_session(response, user)
    return user


def verify_google_credential(credential: str) -> dict:
    """Validates a Google ID token (signature, audience, expiry). Patched in tests."""
    if not settings.google_client_id:
        raise HTTPException(503, "Google sign-in is not configured")
    from google.auth.transport import requests as g_requests
    from google.oauth2 import id_token

    try:
        return id_token.verify_oauth2_token(credential, g_requests.Request(), settings.google_client_id)
    except ValueError:
        raise HTTPException(401, "Invalid Google credential")
    except Exception:
        # e.g. Google's certificates cannot be fetched; details stay in the server log
        logger.warning("Google credential verification unavailable", exc_info=True)
        raise HTTPException(503, "Google sign-in is temporarily unavailable")


@router.post("/google", response_model=UserOut)
def google_login(data: GoogleIn, response: Response, db: Session = Depends(get_db)):
    info = verify_google_credential(data.credential)
    if not info.get("email_verified"):
        raise HTTPException(401, "Google email is not verified")
    email = info["email"].lower()
    sub = info["sub"]
    user = db.scalar(select(User).where(User.google_sub == sub)) or \
        db.scalar(select(User).where(User.email == email))
    if user:
        if user.google_sub and user.google_sub != sub:
            raise HTTPException(401, "Invalid Google credential")
        if not user.google_sub:
            user.google_sub = sub
            db.commit()
        _check_can_login(user)
        _set_session(response, user)
        return user

    if data.school_id is None:
        # Frontend then asks the person to pick a school and calls this endpoint again
        raise HTTPException(409, "REGISTRATION_REQUIRED")
    if not db.get(School, data.school_id):
        raise HTTPException(400, "Selected school does not exist")
    if not data.phone or not data.class_studied or data.batch_year is None:
        raise HTTPException(422, "Contact number, last class studied and year passed out are required")
    user = User(email=email, google_sub=sub, first_name=info.get("given_name") or email.split("@")[0],
                last_name=info.get("family_name") or "", phone=data.phone, role=data.role,
                status=RegStatus.PENDING.value, school_id=data.school_id)
    db.add(user)
    try:
        db.flush()
        _add_batch_profile(db, user, data)
        db.commit()
    except IntegrityError:
        # A concurrent first sign-in with the same account won the race
        db.rollback()
        raise HTTPException(409, "An account with this email already exists")
    db.refresh(user)
    response.status_code = 201
    return user


@router.post("/refresh", response_model=UserOut)
def refresh(request: Request, response: Response, db: Session = Depends(get_db)):
    """Issues a new access cookie from the refresh cookie. Cookie only: never read from a header."""
    token = request.cookies.get(REFRESH_COOKIE_NAME)
    user_id = decode_refresh_token(token) if token else None
    user = db.get(User, user_id) if user_id else None
    if not user or not user.is_active or user.status != RegStatus.APPROVED.value:
        raise HTTPException(401, "Not authenticated")
    _set_access_cookie(response, user)
    return user


@router.post("/logout", status_code=204)
def logout(response: Response):
    response.delete_cookie(COOKIE_NAME, path="/")
    response.delete_cookie(REFRESH_COOKIE_NAME, path=REFRESH_COOKIE_PATH)


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(current_user)):
    return user


@router.post("/change-password", status_code=204)
def change_password(data: ChangePasswordIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    if not verify_password(data.current_password, user.password_hash):
        raise HTTPException(400, "Current password is incorrect")
    user.password_hash = hash_password(data.new_password)
    db.commit()


@router.post("/forgot-password")
def forgot_password(data: ForgotIn, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == data.email.lower()))
    if user and user.is_active:
        raw, hashed = new_reset_token()
        db.add(PasswordResetToken(user_id=user.id, token_hash=hashed, expires_at=utcnow() + timedelta(hours=1)))
        db.commit()
        link = f"{settings.frontend_url.rstrip('/')}/reset-password?token={raw}"
        send_email(user.email, "Reset your School Alumni Portal password",
                   f"Use this link within one hour to choose a new password:\n\n{link}\n\n"
                   "If you did not request this, ignore this email.")
        if settings.is_local and not settings.smtp_host:
            # Local development convenience only: no mail server is available to deliver the link
            logger.info("LOCAL DEV password reset link: %s", link)
    # Same response whether or not the account exists (prevents account enumeration)
    return {"message": "If the email is registered, a reset link has been sent"}


@router.post("/reset-password", status_code=204)
def reset_password(data: ResetIn, db: Session = Depends(get_db)):
    tok = db.scalar(select(PasswordResetToken).where(PasswordResetToken.token_hash == hash_reset_token(data.token)))
    if not tok or tok.used or tok.expires_at < utcnow():
        raise HTTPException(400, "Reset link is invalid or has expired")
    user = db.get(User, tok.user_id)
    user.password_hash = hash_password(data.new_password)
    tok.used = True
    db.commit()
