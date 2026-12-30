from unittest.mock import patch

from conftest import make_client, png_bytes


def test_locations_limited_to_andhra_pradesh(client):
    assert client.get("/api/locations/state").json()["name"] == "Andhra Pradesh"
    districts = client.get("/api/locations/districts").json()
    assert len(districts) == 26
    konaseema = next(d for d in districts if "Konaseema" in d["name"])
    mandals = client.get("/api/locations/mandals", params={"district_id": konaseema["id"]}).json()
    assert "Mamidikuduru" in [m["name"] for m in mandals]


def test_school_location_validation(admin, client):
    districts = client.get("/api/locations/districts").json()
    d1, d2 = districts[0], districts[1]
    m2 = client.get("/api/locations/mandals", params={"district_id": d2["id"]}).json()[0]
    r = admin.post("/api/schools", json={"name": "Bad School", "code": "BAD1", "district_id": d1["id"],
                                         "mandal_id": m2["id"]})
    assert r.status_code == 400  # mandal not in district


def test_roles_cannot_login_until_approved(client):
    r = client.post("/api/auth/login", json={"email": "pending.student@alumni.edu.in", "password": "student@123"})
    assert r.status_code == 403
    r = client.post("/api/auth/login", json={"email": "admin@schoolalumni.edu.in", "password": "wrong"})
    assert r.status_code == 401


BATCH = {"phone": "9876500001", "class_studied": "10th", "batch_year": 2018}


def test_registration_approval_workflow(client, hm, meo, school_id):
    r = client.post("/api/auth/register", json={
        "email": "new.student@example.com", "password": "Secret123", "first_name": "New", "last_name": "Student",
        "school_id": school_id, **BATCH, "occupation": "Studying B.Sc", "company": "SKR College",
        "contact_email": "new.contact@example.com", "connect_reason": "Mentor juniors"})
    assert r.status_code == 201 and r.json()["status"] == "PENDING"
    uid = r.json()["id"]
    assert client.post("/api/auth/login", json={"email": "new.student@example.com", "password": "Secret123"}
                       ).status_code == 403
    # MEO cannot approve before the headmaster
    assert meo.post(f"/api/registrations/{uid}/approve").status_code == 409
    assert uid in [u["id"] for u in hm.get("/api/registrations").json()]
    assert hm.post(f"/api/registrations/{uid}/approve").json()["status"] == "APPROVED_BY_HEADMASTER"
    assert uid in [u["id"] for u in meo.get("/api/registrations").json()]
    assert meo.post(f"/api/registrations/{uid}/approve").json()["status"] == "APPROVED"
    assert client.post("/api/auth/login", json={"email": "new.student@example.com", "password": "Secret123"}
                       ).status_code == 200


def test_approvers_can_view_batch_details(client, hm, meo, admin, student, school_id):
    uid = client.post("/api/auth/register", json={
        "email": "detail@example.com", "password": "Secret123", "first_name": "Det", "school_id": school_id,
        **BATCH, "occupation": "Studying B.Sc", "company": "SKR College",
        "contact_email": "det.contact@example.com", "connect_reason": "Mentor juniors"}).json()["id"]
    hm.post(f"/api/registrations/{uid}/approve")
    for approver in (hm, meo, admin):
        d = approver.get(f"/api/registrations/{uid}").json()
        assert d["phone"] == "9876500001" and d["class_studied"] == "10th" and d["batch_year"] == 2018
        assert d["occupation"] == "Studying B.Sc" and d["company"] == "SKR College"
        assert d["contact_email"] == "det.contact@example.com" and d["connect_reason"] == "Mentor juniors"
    assert student.get(f"/api/registrations/{uid}").status_code == 403
    # a pending applicant is not listed in the alumni directory, nor reachable by id
    listed = student.get("/api/alumni").json()
    assert "Det" not in [a["name"] for a in listed]
    meo.post(f"/api/registrations/{uid}/approve")
    assert "Det" in [a["name"] for a in student.get("/api/alumni").json()]


def test_registration_requires_batch_details(client, school_id):
    base = {"email": "nb@example.com", "password": "Secret123", "first_name": "NB", "school_id": school_id}
    assert client.post("/api/auth/register", json={**base, **BATCH, "class_studied": ""}).status_code == 422
    assert client.post("/api/auth/register", json={**base, "class_studied": "10th", "batch_year": 2018}
                       ).status_code == 422  # contact number missing
    assert client.post("/api/auth/register", json={**base, "phone": "12", "class_studied": "10th",
                                                   "batch_year": 2018}).status_code == 422
    assert client.post("/api/auth/register", json={**base, **BATCH, "contact_email": "not-an-email"}
                       ).status_code == 422
    assert client.post("/api/auth/register", json={**base, **BATCH}).status_code == 201  # optional fields omitted


def test_reject_flow(client, hm, admin, school_id):
    uid = client.post("/api/auth/register", json={
        "email": "rej@example.com", "password": "Secret123", "first_name": "Rej", "school_id": school_id,
        **BATCH}).json()["id"]
    r = hm.post(f"/api/registrations/{uid}/reject", json={"reason": "Not a student"})
    assert r.json()["status"] == "REJECTED" and r.json()["is_active"] is False
    assert client.post("/api/auth/login", json={"email": "rej@example.com", "password": "Secret123"}).status_code == 403


def test_weak_password_rejected(client, school_id):
    r = client.post("/api/auth/register", json={"email": "weak@example.com", "password": "abc", "first_name": "W",
                                                "school_id": school_id})
    assert r.status_code == 422


def test_role_permissions(student, hm, meo, school_id):
    assert student.get("/api/admin/stats").status_code == 403
    assert student.post("/api/schools", json={}).status_code == 403
    assert student.post("/api/staff", json={"name": "x", "designation": "y"}).status_code == 403
    assert hm.get("/api/admin/users").status_code == 403
    assert hm.put(f"/api/schools/{school_id}", json={"name": "Renamed"}).status_code == 403
    assert hm.put(f"/api/schools/{school_id}", json={"headmaster_note": "Hello"}).status_code == 200


def test_unauthenticated_content_is_blocked(client, school_id):
    assert client.get("/api/staff", params={"school_id": school_id}).status_code == 401


def test_headmaster_content_crud_and_student_view(hm, student, school_id):
    r = hm.post("/api/news", json={"title": "Draft", "content": "secret", "is_published": False})
    assert r.status_code == 201
    nid = r.json()["id"]
    titles = [n["title"] for n in student.get("/api/news", params={"school_id": school_id}).json()]
    assert "Draft" not in titles
    titles = [n["title"] for n in hm.get("/api/news", params={"school_id": school_id}).json()]
    assert "Draft" in titles
    assert hm.delete(f"/api/news/{nid}").status_code == 204

    r = hm.post("/api/staff", json={"name": "Teacher", "designation": "Teacher"})
    sid = r.json()["id"]
    assert hm.delete(f"/api/staff/{sid}").status_code == 204
    assert sid not in [s["id"] for s in student.get("/api/staff", params={"school_id": school_id}).json()]


def test_image_upload_and_media(hm, student, client):
    r = hm.post("/api/uploads", params={"category": "staff"}, files={"file": ("a.png", png_bytes(), "image/png")})
    assert r.status_code == 200
    url = r.json()["url"]
    assert url.startswith("/api/media/staff/")
    assert client.get(url).status_code == 200
    # not an image
    bad = hm.post("/api/uploads", params={"category": "staff"}, files={"file": ("a.png", b"not an image", "image/png")})
    assert bad.status_code == 400
    # students may only upload profile pictures
    assert student.post("/api/uploads", params={"category": "news"},
                        files={"file": ("a.png", png_bytes(), "image/png")}).status_code == 403
    ok = student.post("/api/uploads", params={"category": "profiles"},
                      files={"file": ("a.png", png_bytes(), "image/png")})
    assert ok.status_code == 200
    # external image URLs are rejected
    assert student.put("/api/users/me", json={"photo_url": "https://evil.example/x.png"}).status_code == 422
    assert student.put("/api/users/me", json={"photo_url": ok.json()["url"]}).status_code == 200
    assert client.get("/api/media/../../etc/passwd").status_code == 404


def test_event_registration(hm, student, school_id):
    events = student.get("/api/events", params={"school_id": school_id}).json()
    eid = events[0]["id"]
    r = student.post(f"/api/events/{eid}/register")
    assert r.status_code == 200 and r.json()["is_registered"] is True
    assert student.post(f"/api/events/{eid}/register").status_code == 409
    regs = hm.get(f"/api/events/{eid}/registrations").json()
    assert regs and hm.patch(f"/api/events/{eid}/registrations/{regs[0]['id']}",
                             json={"attended": True}).json()["attended"] is True
    assert student.get(f"/api/events/{eid}/registrations").status_code == 403


def test_alumni_privacy_contact_requests_and_audit(student, alumni, admin, school_id):
    directory = student.get("/api/alumni", params={"school_id": school_id}).json()
    private = next(a for a in directory if a["name"].startswith("Lakshmi"))
    public = next(a for a in directory if a["name"].startswith("Kiran"))
    assert private["contact_email"] is None and public["contact_email"] is not None
    # viewing is audited
    student.get(f"/api/alumni/{private['id']}")
    logs = admin.get("/api/admin/audit/profile-views").json()
    assert any(l["alumni_id"] == private["id"] and l["viewer_name"].startswith("Anil") for l in logs)

    r = student.post(f"/api/alumni/{private['id']}/contact-requests", json={"message": "Hi, mentoring?"})
    assert r.status_code == 201
    assert student.get(f"/api/alumni/{private['id']}").json()["contact_email"] is None
    lakshmi = make_client("alumni2@alumni.edu.in", "alumni@123")
    incoming = lakshmi.get("/api/contact-requests/incoming").json()
    assert incoming[0]["status"] == "PENDING"
    assert lakshmi.post(f"/api/contact-requests/{incoming[0]['id']}/respond", json={"approve": True}).status_code == 200
    assert student.get(f"/api/alumni/{private['id']}").json()["contact_email"] == "alumni2@alumni.edu.in"


def test_alumni_profile_upsert(alumni):
    r = alumni.put("/api/alumni/me", json={"batch_year": 2005, "occupation": "Engineer", "allow_contact_requests": True,
                                           "linkedin_url": "https://linkedin.com/in/x"})
    assert r.status_code == 200
    assert alumni.put("/api/alumni/me", json={"linkedin_url": "javascript:alert(1)"}).status_code == 422


def test_admin_user_management_and_stats(admin, client, school_id):
    r = admin.post("/api/admin/users", json={"email": "hm2@example.com", "password": "Secret123", "first_name": "H",
                                             "role": "HEADMASTER", "school_id": school_id})
    assert r.status_code == 400
    assert "Create head masters from the Head Masters section" in r.json()["detail"]
    r = admin.post("/api/admin/users", json={"email": "stud2@example.com", "password": "Secret123", "first_name": "S",
                                             "role": "STUDENT", "school_id": school_id})
    assert r.status_code == 201
    uid = r.json()["id"]
    assert admin.put(f"/api/admin/users/{uid}", json={"is_active": False}).json()["is_active"] is False
    assert client.post("/api/auth/login", json={"email": "stud2@example.com", "password": "Secret123"}).status_code == 403
    me = admin.get("/api/auth/me").json()
    assert admin.put(f"/api/admin/users/{me['id']}", json={"is_active": False}).status_code == 400
    stats = admin.get("/api/admin/stats").json()
    assert stats["schools"] >= 1 and "ADMIN" in stats["users_by_role"]


def test_headmaster_creation_and_approval_workflow(admin, meo, client):
    meo_info = meo.get("/api/auth/me").json()
    did, mid = meo_info["district_id"], meo_info["mandal_id"]
    s1 = admin.post("/api/schools", json={"name": "HM Test School 1", "code": "HMTS1",
                                          "district_id": did, "mandal_id": mid}).json()
    s2 = admin.post("/api/schools", json={"name": "HM Test School 2", "code": "HMTS2",
                                          "district_id": did, "mandal_id": mid}).json()

    # Admin cannot create headmaster via /admin/users
    err = admin.post("/api/admin/users", json={"email": "admin.hm@example.com", "password": "Secret123",
                                               "first_name": "AdminHM", "role": "HEADMASTER", "school_id": s1["id"]})
    assert err.status_code == 400
    assert "Create head masters from the Head Masters section" in err.json()["detail"]

    # Admin creates headmaster via /headmasters -> PENDING
    r1 = admin.post("/api/headmasters", json={"email": "admin.hm@example.com", "password": "Secret123",
                                              "first_name": "AdminHM", "last_name": "One",
                                              "phone": "9876543210", "school_id": s1["id"]})
    assert r1.status_code == 201
    hm1 = r1.json()
    assert hm1["status"] == "PENDING"
    assert client.post("/api/auth/login", json={"email": "admin.hm@example.com", "password": "Secret123"}).status_code == 403

    # MEO approves admin-created headmaster -> APPROVED
    appr = meo.post(f"/api/headmasters/{hm1['id']}/approve")
    assert appr.status_code == 200
    assert appr.json()["status"] == "APPROVED"
    assert client.post("/api/auth/login", json={"email": "admin.hm@example.com", "password": "Secret123"}).status_code == 200

    # MEO creates headmaster via /headmasters -> Auto-approved
    r2 = meo.post("/api/headmasters", json={"email": "meo.hm@example.com", "password": "Secret123",
                                            "first_name": "MeoHM", "last_name": "Two",
                                            "phone": "9876543211", "school_id": s2["id"]})
    assert r2.status_code == 201
    hm2 = r2.json()
    assert hm2["status"] == "APPROVED"
    assert client.post("/api/auth/login", json={"email": "meo.hm@example.com", "password": "Secret123"}).status_code == 200


def test_school_needs_and_meo_approval_workflow(hm, meo, student, school_id):
    # HM posts a need -> PENDING_MEO
    r = hm.post("/api/needs", json={
        "school_id": school_id,
        "title": "Solar Power Inverter System",
        "category": "Infrastructure",
        "description": "5kVA solar backup for science lab and computers during power outages.",
        "target_amount": 120000.0,
        "urgency": "High",
    })
    assert r.status_code == 201
    need = r.json()
    assert need["status"] == "PENDING_MEO"
    nid = need["id"]

    # Student cannot see PENDING_MEO need
    needs_student = student.get("/api/needs", params={"school_id": school_id}).json()
    assert nid not in [n["id"] for n in needs_student]

    # MEO can see and approve the need
    needs_meo = meo.get("/api/needs", params={"school_id": school_id, "status": "PENDING_MEO"}).json()
    assert nid in [n["id"] for n in needs_meo]

    appr = meo.post(f"/api/needs/{nid}/approve")
    assert appr.status_code == 200 and appr.json()["status"] == "APPROVED"

    # Student can now see the approved need
    needs_student = student.get("/api/needs", params={"school_id": school_id}).json()
    assert nid in [n["id"] for n in needs_student]

    # HM registers donor against this need
    d_res = hm.post("/api/donors", json={
        "school_id": school_id,
        "need_id": nid,
        "name": "Alumni Batch of 2000",
        "support_type": "Financial Contribution",
        "contribution": "Funded 5kVA Solar Inverter",
        "amount": 120000.0,
        "year": 2026,
        "message": "Happy to power our school's lab!",
    })
    assert d_res.status_code == 201
    donor = d_res.json()
    assert donor["need_id"] == nid
    assert donor["need_title"] == "Solar Power Inverter System"

    # Fulfill the need
    f_res = hm.post(f"/api/needs/{nid}/fulfill")
    assert f_res.status_code == 200 and f_res.json()["status"] == "FULFILLED"


def test_alumni_offering_disclaimer_and_hm_approval_workflow(alumni, hm, student, school_id):
    # Submitting without disclaimer signed is rejected
    bad_res = alumni.post("/api/offerings", json={
        "school_id": school_id,
        "offering_type": "Mentoring",
        "title": "Mathematics Mentoring for 10th",
        "description": "Weekly problem solving sessions.",
        "session_type": "Online",
        "availability": "Sundays 10 AM",
        "disclaimer_signed": False,
    })
    assert bad_res.status_code == 400
    assert "Disclaimer" in bad_res.json()["detail"]

    # Submitting with signed disclaimer succeeds
    good_res = alumni.post("/api/offerings", json={
        "school_id": school_id,
        "offering_type": "Mentoring",
        "title": "Mathematics Mentoring for 10th",
        "description": "Weekly problem solving sessions and board exam preparation.",
        "session_type": "Online",
        "target_audience": "Class 10 Students",
        "availability": "Sundays 10 AM - 11 AM",
        "mentoring_plan": "Online video calls with teacher present to monitor.",
        "duration_hours": "6 weeks",
        "disclaimer_signed": True,
        "disclaimer_signature_name": "Ravi Teja",
    })
    assert good_res.status_code == 201
    offering = good_res.json()
    assert offering["status"] == "PENDING_REVIEW"
    assert offering["disclaimer_signature_name"] == "Ravi Teja"
    oid = offering["id"]

    # Student cannot see unapproved offering
    st_offs = student.get("/api/offerings", params={"school_id": school_id}).json()
    assert oid not in [o["id"] for o in st_offs]

    # HM reviews and approves offering
    hm_appr = hm.post(f"/api/offerings/{oid}/approve", json={"hm_notes": "Approved for 10th A section"})
    assert hm_appr.status_code == 200
    assert hm_appr.json()["status"] == "APPROVED"
    assert hm_appr.json()["hm_notes"] == "Approved for 10th A section"

    # Now student can see the approved offering
    st_offs = student.get("/api/offerings", params={"school_id": school_id}).json()
    assert oid in [o["id"] for o in st_offs]

    # Alumnus can view in my offerings
    my_offs = alumni.get("/api/offerings/mine").json()
    assert oid in [o["id"] for o in my_offs]


def test_meo_district_stats(meo):
    s = meo.get("/api/stats/district").json()
    assert "Konaseema" in s["district"] and s["schools"] >= 1


def test_google_login_flow(client, school_id):
    info = {"sub": "g-123", "email": "gnew@gmail.com", "email_verified": True, "given_name": "G", "family_name": "User"}
    with patch("app.routers.auth.verify_google_credential", return_value=info):
        r = client.post("/api/auth/google", json={"credential": "tok"})
        assert r.status_code == 409 and r.json()["detail"] == "REGISTRATION_REQUIRED"
        assert client.post("/api/auth/google", json={"credential": "tok", "school_id": school_id}
                           ).status_code == 422  # batch details missing
        r = client.post("/api/auth/google", json={"credential": "tok", "school_id": school_id, **BATCH})
        assert r.status_code == 201 and r.json()["status"] == "PENDING"
        assert client.post("/api/auth/google", json={"credential": "tok"}).status_code == 403
    admin_info = {"sub": "g-admin", "email": "admin@schoolalumni.edu.in", "email_verified": True}
    with patch("app.routers.auth.verify_google_credential", return_value=admin_info):
        c = client
        r = c.post("/api/auth/google", json={"credential": "tok"})
        assert r.status_code == 200 and r.json()["role"] == "ADMIN"
        assert c.get("/api/auth/me").status_code == 200


def test_password_change_and_reset(client, school_id):
    c = make_client("student2@alumni.edu.in", "student@123")
    assert c.post("/api/auth/change-password", json={"current_password": "bad", "new_password": "Newpass123"}
                  ).status_code == 400
    assert c.post("/api/auth/change-password", json={"current_password": "student@123", "new_password": "Newpass123"}
                  ).status_code == 204
    assert client.post("/api/auth/forgot-password", json={"email": "nobody@example.com"}).status_code == 200
    assert client.post("/api/auth/reset-password", json={"token": "bogus", "new_password": "Newpass123"}
                       ).status_code == 400


def test_hm_message_page(hm, student, school_id):
    img = hm.post("/api/uploads", params={"category": "schools"}, files={"file": ("h.png", png_bytes(), "image/png")}).json()["url"]
    assert hm.put(f"/api/schools/{school_id}", json={"headmaster_note": "Work hard", "headmaster_photo_url": img}).status_code == 200
    r = student.get(f"/api/schools/{school_id}/hm-message").json()
    assert r["message"] == "Work hard" and r["headmaster_photo_url"] == img and r["headmaster_name"].startswith("Ramesh")
