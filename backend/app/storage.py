"""Image storage: local disk, AWS S3, or both. Files are always served through
/api/media/<key>, so the browser URL is identical for every backend. The S3
bucket stays private; the API redirects to a short-lived presigned URL."""
import io
import logging
import os
import uuid
from typing import Optional

from fastapi import HTTPException, UploadFile
from PIL import Image, UnidentifiedImageError

from .config import get_settings

settings = get_settings()
logger = logging.getLogger("storage")

ALLOWED_FORMATS = {"JPEG": ".jpg", "PNG": ".png", "GIF": ".gif", "WEBP": ".webp"}
CONTENT_TYPES = {".jpg": "image/jpeg", ".png": "image/png", ".gif": "image/gif", ".webp": "image/webp"}
CATEGORIES = {"profiles", "schools", "staff", "facilities", "news", "events", "donors"}

_s3_client = None


def _s3():
    global _s3_client
    if _s3_client is None:
        import boto3

        _s3_client = boto3.client("s3", region_name=settings.s3_region)
    return _s3_client


def uses_local() -> bool:
    return settings.storage_backend in ("local", "both")


def uses_s3() -> bool:
    return settings.storage_backend in ("s3", "both")


def _s3_key(key: str) -> str:
    return f"{settings.s3_prefix.strip('/')}/{key}"


async def save_image(file: UploadFile, category: str) -> str:
    """Validates the upload is a real image, stores it, returns the public media URL path."""
    if category not in CATEGORIES:
        raise HTTPException(400, "Invalid upload category")
    limit = settings.max_upload_mb * 1024 * 1024
    data = await file.read(limit + 1)
    if len(data) > limit:
        raise HTTPException(413, f"Image must be smaller than {settings.max_upload_mb} MB")
    try:
        with Image.open(io.BytesIO(data), formats=list(ALLOWED_FORMATS)) as img:
            img.verify()
            fmt = img.format
    except (UnidentifiedImageError, OSError, SyntaxError):
        raise HTTPException(400, "File is not a valid image")
    ext = ALLOWED_FORMATS.get(fmt or "")
    if not ext:
        raise HTTPException(400, "Only JPEG, PNG, GIF or WEBP images are allowed")

    key = f"{category}/{uuid.uuid4().hex}{ext}"
    if uses_local():
        path = os.path.join(settings.upload_dir, key)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as fh:
            fh.write(data)
    if uses_s3():
        if not settings.s3_bucket:
            raise HTTPException(500, "Storage is not configured")
        try:
            _s3().put_object(Bucket=settings.s3_bucket, Key=_s3_key(key), Body=data,
                             ContentType=CONTENT_TYPES[ext], ServerSideEncryption="AES256")
        except Exception:
            logger.error("S3 upload failed", exc_info=True)
            raise HTTPException(502, "Could not store image")
    return f"/api/media/{key}"


def local_path(key: str) -> Optional[str]:
    base = os.path.abspath(settings.upload_dir)
    path = os.path.abspath(os.path.join(base, key))
    if not path.startswith(base + os.sep):  # path traversal guard
        return None
    return path if os.path.isfile(path) else None


def presigned_url(key: str) -> Optional[str]:
    if not (uses_s3() and settings.s3_bucket):
        return None
    try:
        return _s3().generate_presigned_url(
            "get_object", Params={"Bucket": settings.s3_bucket, "Key": _s3_key(key)}, ExpiresIn=300)
    except Exception:
        logger.error("S3 presign failed", exc_info=True)
        return None
