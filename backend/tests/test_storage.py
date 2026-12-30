import asyncio
import io

from fastapi import UploadFile

from app import storage
from conftest import png_bytes


class FakeS3:
    def __init__(self):
        self.objects = {}

    def put_object(self, Bucket, Key, Body, **kw):
        self.objects[(Bucket, Key)] = Body

    def generate_presigned_url(self, op, Params, ExpiresIn):
        return f"https://{Params['Bucket']}.s3.amazonaws.com/{Params['Key']}?sig=x"


def test_both_backend_writes_local_and_s3_and_redirects(monkeypatch, client):
    fake = FakeS3()
    monkeypatch.setattr(storage, "_s3", lambda: fake)
    monkeypatch.setattr(storage.settings, "storage_backend", "both")
    monkeypatch.setattr(storage.settings, "s3_bucket", "test-bucket")
    up = UploadFile(file=io.BytesIO(png_bytes()), filename="a.png")
    url = asyncio.run(storage.save_image(up, "schools"))
    key = url.replace("/api/media/", "")
    assert ("test-bucket", f"uploads/{key}") in fake.objects
    assert storage.local_path(key)

    # S3-only: local copy is ignored and the API redirects to a presigned URL
    monkeypatch.setattr(storage.settings, "storage_backend", "s3")
    r = client.get(url, follow_redirects=False)
    assert r.status_code == 302 and r.headers["location"].startswith("https://test-bucket.s3.amazonaws.com/uploads/")
