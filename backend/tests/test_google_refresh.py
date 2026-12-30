"""Google sign-in edge cases, /auth/refresh and token-type enforcement. Google verification is mocked."""
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.database import SessionLocal
from app.main import app
from app.models import User
from app.security import create_access_token, create_refresh_token

BATCH = {"phone": "9876500002", "class_studied": "10th", "batch_year": 2018}
VERIFY = "app.routers.auth.verify_google_credential"


def _info(sub, email):
    return {"sub": sub, "email": email, "email_verified": True, "given_name": "Gee", "family_name": "User"}


def _google(client, sub, email, **body):
    with patch(VERIFY, return_value=_info(sub, email)):
        return client.post("/api/auth/google", json={"credential": "tok", **body})


def _approved_google_client(hm, meo, school_id, sub, email, role="STUDENT"):
    """Signs up through Google, has the approvers approve the account, then logs in through Google."""
    r = _google(TestClient(app), sub, email, school_id=school_id, role=role, **BATCH)
    assert r.status_code == 201
    uid = r.json()["id"]
    assert hm.post(f"/api/registrations/{uid}/approve").status_code == 200
    assert meo.post(f"/api/registrations/{uid}/approve").status_code == 200
    c = TestClient(app)
    r = _google(c, sub, email)
    assert r.status_code == 200
    return c, uid


def _set_active(uid, value):
    with SessionLocal() as db:
        db.get(User, uid).is_active = value
        db.commit()


def test_google_signup_is_pending_and_matches_normal_signup(client, school_id):
    google = _google(client, "g-same-1", "g.same1@example.com", school_id=school_id, **BATCH)
    normal = client.post("/api/auth/register", json={
        "email": "n.same1@example.com", "password": "Secret123", "first_name": "N", "school_id": school_id, **BATCH})
    assert google.status_code == normal.status_code == 201
    assert google.json()["status"] == normal.json()["status"] == "PENDING"
    assert google.json()["role"] == normal.json()["role"] == "STUDENT"  # same default role
    assert "sp_session" not in client.cookies and "sp_refresh" not in client.cookies  # no tokens until approved

    google_alumni = _google(client, "g-same-2", "g.same2@example.com", school_id=school_id, role="ALUMNI", **BATCH)
    assert google_alumni.json()["role"] == "ALUMNI"
    # roles outside the self-registration set are rejected, exactly like normal signup
    assert _google(client, "g-same-3", "g.same3@example.com", school_id=school_id, role="ADMIN", **BATCH
                   ).status_code == 422


def test_google_signup_rejects_unknown_school_and_unverified_email(client):
    assert _google(client, "g-bad-1", "g.bad1@example.com", school_id=999999, **BATCH).status_code == 400
    unverified = {**_info("g-bad-2", "g.bad2@example.com"), "email_verified": False}
    with patch(VERIFY, return_value=unverified):
        assert client.post("/api/auth/google", json={"credential": "tok"}).status_code == 401


def test_google_verification_failures_are_generic(client):
    with patch("google.oauth2.id_token.verify_oauth2_token", side_effect=ValueError("bad signature at /secret/x")):
        r = client.post("/api/auth/google", json={"credential": "tok"})
    assert r.status_code == 401 and r.json()["detail"] == "Invalid Google credential"
    with patch("google.oauth2.id_token.verify_oauth2_token", side_effect=OSError("certs unreachable: 10.0.0.1")):
        r = client.post("/api/auth/google", json={"credential": "tok"})
    assert r.status_code == 503 and "10.0.0.1" not in r.text


def test_approved_google_user_logs_in_and_refresh_works(hm, meo, school_id):
    c, _ = _approved_google_client(hm, meo, school_id, "g-ref-1", "g.ref1@example.com")
    assert c.get("/api/auth/me").status_code == 200

    refreshed = c.post("/api/auth/refresh")
    assert refreshed.status_code == 200
    assert any(h.startswith("sp_session=") for h in refreshed.headers.get_list("set-cookie"))

    # the login response sets a refresh cookie that is HttpOnly, SameSite and limited to the refresh endpoint
    login = _google(TestClient(app), "g-ref-1", "g.ref1@example.com")
    refresh_cookie = next(h for h in login.headers.get_list("set-cookie") if h.startswith("sp_refresh="))
    assert "HttpOnly" in refresh_cookie and "SameSite=strict" in refresh_cookie
    assert "Path=/api/auth/refresh" in refresh_cookie

    # access cookie lost/expired -> refresh restores the session
    c.cookies.delete("sp_session")
    assert c.get("/api/auth/me").status_code == 401
    r = c.post("/api/auth/refresh")
    assert r.status_code == 200 and r.json()["email"] == "g.ref1@example.com"
    assert c.get("/api/auth/me").status_code == 200

    # POST only
    assert c.get("/api/auth/refresh").status_code == 405


def test_refresh_without_cookie_is_rejected(client):
    r = client.post("/api/auth/refresh")
    assert r.status_code == 401 and r.json()["detail"] == "Not authenticated"


def test_refresh_rejected_for_deactivated_user(hm, meo, school_id):
    c, uid = _approved_google_client(hm, meo, school_id, "g-ref-2", "g.ref2@example.com")
    _set_active(uid, False)
    try:
        assert c.post("/api/auth/refresh").status_code == 401
        assert c.get("/api/auth/me").status_code == 403  # access token is also re-checked on every request
    finally:
        _set_active(uid, True)
    assert c.post("/api/auth/refresh").status_code == 200


def test_refresh_rejected_for_unapproved_user(hm, meo, school_id):
    c, uid = _approved_google_client(hm, meo, school_id, "g-ref-3", "g.ref3@example.com")
    with SessionLocal() as db:
        db.get(User, uid).status = "PENDING"
        db.commit()
    assert c.post("/api/auth/refresh").status_code == 401


def test_logout_clears_refresh_cookie(hm, meo, school_id):
    c, _ = _approved_google_client(hm, meo, school_id, "g-ref-4", "g.ref4@example.com")
    assert c.post("/api/auth/logout").status_code == 204
    assert c.post("/api/auth/refresh").status_code == 401


def test_token_type_is_enforced(hm, meo, school_id):
    _, uid = _approved_google_client(hm, meo, school_id, "g-typ-1", "g.typ1@example.com")
    access, refresh = create_access_token(uid), create_refresh_token(uid)

    # a refresh token must never work as an access token: neither as cookie nor through the Bearer fallback
    bearer = TestClient(app)
    assert bearer.get("/api/auth/me", headers={"Authorization": f"Bearer {access}"}).status_code == 200
    assert bearer.get("/api/auth/me", headers={"Authorization": f"Bearer {refresh}"}).status_code == 401
    cookie = TestClient(app)
    cookie.cookies.set("sp_session", refresh, domain="testserver", path="/")
    assert cookie.get("/api/auth/me").status_code == 401

    # and an access token must not work as a refresh token
    other = TestClient(app)
    other.cookies.set("sp_refresh", access, domain="testserver", path="/api/auth/refresh")
    assert other.post("/api/auth/refresh").status_code == 401

    # the refresh endpoint ignores the Authorization header
    assert TestClient(app).post("/api/auth/refresh", headers={"Authorization": f"Bearer {refresh}"}
                                ).status_code == 401


def test_token_without_type_is_rejected(hm, meo, school_id):
    import jwt
    from app.security import ALGORITHM, settings
    _, uid = _approved_google_client(hm, meo, school_id, "g-typ-2", "g.typ2@example.com")
    legacy = jwt.encode({"sub": str(uid)}, settings.secret_key, algorithm=ALGORITHM)
    assert TestClient(app).get("/api/auth/me", headers={"Authorization": f"Bearer {legacy}"}).status_code == 401


def test_different_google_account_for_same_email_is_blocked(hm, meo, school_id):
    _approved_google_client(hm, meo, school_id, "g-dup-1", "g.dup1@example.com")
    r = _google(TestClient(app), "g-dup-OTHER", "g.dup1@example.com")
    assert r.status_code == 401 and r.json()["detail"] == "Invalid Google credential"
    assert _google(TestClient(app), "g-dup-1", "g.dup1@example.com").status_code == 200  # the real owner still works


def test_google_only_user_cannot_password_login_or_change_password(hm, meo, school_id):
    c, uid = _approved_google_client(hm, meo, school_id, "g-pw-1", "g.pw1@example.com")
    with SessionLocal() as db:
        assert db.get(User, uid).password_hash is None
    for pwd in ("", "Secret123", "x" * 200):
        r = TestClient(app).post("/api/auth/login", json={"email": "g.pw1@example.com", "password": pwd})
        assert r.status_code == 401 and r.json()["detail"] == "Invalid email or password"
    r = c.post("/api/auth/change-password", json={"current_password": "Secret123", "new_password": "Newpass123"})
    assert r.status_code == 400
    with SessionLocal() as db:
        assert db.get(User, uid).password_hash is None


def test_existing_password_user_gets_google_linked_on_first_google_login(client):
    first = _google(client, "g-link-1", "student1@alumni.edu.in")
    assert first.status_code == 200 and first.json()["email"] == "student1@alumni.edu.in"
    assert _google(TestClient(app), "g-link-other", "student1@alumni.edu.in").status_code == 401
    # password login keeps working for users that have one
    assert TestClient(app).post("/api/auth/login", json={"email": "student1@alumni.edu.in", "password": "student@123"}
                                ).status_code == 200


def test_refresh_cookie_not_sent_to_other_paths(hm, meo, school_id):
    c, _ = _approved_google_client(hm, meo, school_id, "g-path-1", "g.path1@example.com")
    me = c.get("/api/auth/me").request.headers.get("cookie", "")
    assert "sp_session" in me and "sp_refresh" not in me
    assert "sp_refresh" in c.post("/api/auth/refresh").request.headers.get("cookie", "")
