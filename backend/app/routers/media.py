import mimetypes
import re

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import FileResponse, RedirectResponse
from sqlalchemy.orm import Session

from .. import storage
from ..database import get_db
from ..deps import current_user, require_roles
from ..models import Role, User
from ..schemas import ProfileUpdate, UserOut

router = APIRouter(tags=["users & media"])


@router.put("/users/me", response_model=UserOut)
def update_me(data: ProfileUpdate, db: Session = Depends(get_db), user: User = Depends(current_user)):
    for k, v in data.model_dump(exclude_unset=True).items():
        if k == "first_name" and v is None:
            continue
        setattr(user, k, v)
    db.commit()
    return user


@router.post("/uploads")
async def upload_image(category: str, file: UploadFile = File(...), user: User = Depends(current_user)):
    """Any signed-in user may upload a profile picture; content images need a manager role."""
    if category != "profiles" and user.role not in (Role.ADMIN.value, Role.HEADMASTER.value):
        raise HTTPException(403, "You do not have permission to upload this kind of image")
    return {"url": await storage.save_image(file, category)}


@router.get("/media/{key:path}")
def media(key: str):
    """Public image delivery. Serves from local disk, or redirects to a short-lived S3 presigned URL."""
    if not re.fullmatch(r"[a-z]+/[0-9a-f]{32}\.(jpg|png|gif|webp)", key):
        raise HTTPException(404, "Image not found")
    path = storage.local_path(key) if storage.uses_local() else None
    if path:
        return FileResponse(path, media_type=mimetypes.guess_type(path)[0] or "application/octet-stream",
                            headers={"Cache-Control": "public, max-age=86400", "X-Content-Type-Options": "nosniff"})
    url = storage.presigned_url(key)
    if url:
        return RedirectResponse(url, status_code=302, headers={"Cache-Control": "private, max-age=120"})
    raise HTTPException(404, "Image not found")
