import io
import os
import tempfile

# Test configuration must be set before the app is imported
_tmp = tempfile.mkdtemp()
os.environ.update({
    "SECRET_KEY": "test-secret-key-test-secret-key-test-secret-key",
    "DATABASE_URL": f"sqlite:///{_tmp}/test.db",
    "UPLOAD_DIR": f"{_tmp}/uploads",
    "SEED_SAMPLE_DATA": "true",
    "ENVIRONMENT": "local",
    "STORAGE_BACKEND": "local",
    "GOOGLE_CLIENT_ID": "test-client-id",
    # Sample-user passwords for the test database only (the tests log in with these)
    "SEED_ADMIN_PASSWORD": "admin@123",
    "SEED_MEO_PASSWORD": "meo@123",
    "SEED_HEADMASTER_PASSWORD": "headmaster@123",
    "SEED_STUDENT_PASSWORD": "student@123",
    "SEED_ALUMNI_PASSWORD": "alumni@123",
})

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from PIL import Image  # noqa: E402

from app.main import app  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def _lifespan():
    with TestClient(app):  # runs startup: create tables + seed
        yield


@pytest.fixture()
def client():
    """Fresh, anonymous client (no cookies) for every test."""
    return TestClient(app)


def make_client(email, password):
    c = TestClient(app)
    r = c.post("/api/auth/login", json={"email": email, "password": password})
    assert r.status_code == 200, r.text
    return c


@pytest.fixture(scope="session")
def admin(_lifespan):
    return make_client("admin@schoolalumni.edu.in", "admin@123")


@pytest.fixture(scope="session")
def meo(_lifespan):
    return make_client("meo@district.edu.in", "meo@123")


@pytest.fixture(scope="session")
def hm(_lifespan):
    return make_client("headmaster@ghshyd.edu.in", "headmaster@123")


@pytest.fixture(scope="session")
def student(_lifespan):
    return make_client("student1@alumni.edu.in", "student@123")


@pytest.fixture(scope="session")
def alumni(_lifespan):
    return make_client("alumni1@alumni.edu.in", "alumni@123")


@pytest.fixture(scope="session")
def school_id(_lifespan):
    return TestClient(app).get("/api/schools", params={"q": "SGGZPHS"}).json()[0]["id"]


def png_bytes():
    buf = io.BytesIO()
    Image.new("RGB", (4, 4), "red").save(buf, "PNG")
    return buf.getvalue()
