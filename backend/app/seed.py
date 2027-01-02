"""Idempotent seeding. Locations are always seeded; sample users/content are seeded when
SEED_SAMPLE_DATA=true and either ENVIRONMENT=local or ALLOW_DEMO_DATA=true (for demos).
Their passwords come from the SEED_*_PASSWORD settings, never from code."""
import logging
import os
import shutil
from datetime import date, timedelta
from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from .config import get_settings
from .location_data import DISTRICTS, STATE
from .models import (AlumniOffering, AlumniProfile, District, Donor, Event, Facility, Mandal, News, RegStatus, Role,
                     School, SchoolNeed, Staff, State, User, utcnow)
from . import storage
from .security import hash_password

logger = logging.getLogger("seed")
settings = get_settings()

KONASEEMA = "Dr. B. R. Ambedkar Konaseema"
MAMIDIKUDURU = "Mamidikuduru"

# (email, first, last, role, status)
SAMPLE_USERS = [
    ("admin@schoolalumni.edu.in", "System", "Admin", Role.ADMIN, RegStatus.APPROVED),
    ("meo@district.edu.in", "District", "Coordinator", Role.MEO, RegStatus.APPROVED),
    ("headmaster@ghshyd.edu.in", "Ramesh", "Kumar", Role.HEADMASTER, RegStatus.APPROVED),
    ("student1@alumni.edu.in", "Anil", "Varma", Role.STUDENT, RegStatus.APPROVED),
    ("student2@alumni.edu.in", "Sneha", "Reddy", Role.STUDENT, RegStatus.APPROVED),
    ("alumni1@alumni.edu.in", "Kiran", "Raju", Role.ALUMNI, RegStatus.APPROVED),
    ("alumni2@alumni.edu.in", "Lakshmi", "Devi", Role.ALUMNI, RegStatus.APPROVED),
    # Waiting for the headmaster, so the approval workflow can be demonstrated immediately
    ("pending.student@alumni.edu.in", "Pavan", "Kalyan", Role.STUDENT, RegStatus.PENDING),
]


def _sample_password(role: Role) -> str:
    name = f"SEED_{role.value}_PASSWORD"
    value = getattr(settings, name.lower())
    if not value:
        raise RuntimeError(f"{name} is not set. Set it in backend/.env (see .env.example) to create the sample users")
    return value


def seed_locations(db: Session) -> None:
    state = db.scalar(select(State).where(State.name == STATE))
    if not state:
        state = State(name=STATE)
        db.add(state)
        db.flush()
    for dname, mandals in DISTRICTS.items():
        district = db.scalar(select(District).where(District.state_id == state.id, District.name == dname))
        if not district:
            district = District(state_id=state.id, name=dname)
            db.add(district)
            db.flush()
        existing = {m.name for m in db.scalars(select(Mandal).where(Mandal.district_id == district.id))}
        for mname in mandals:
            if mname not in existing:
                db.add(Mandal(district_id=district.id, name=mname))
    db.commit()


def seed_sample_data(db: Session) -> None:
    state = db.scalar(select(State).where(State.name == STATE))
    district = db.scalar(select(District).where(District.name == KONASEEMA))
    mandal = db.scalar(select(Mandal).where(Mandal.district_id == district.id, Mandal.name == MAMIDIKUDURU))

    school = db.scalar(select(School).where(School.code == "SGGZPHS-MAM"))
    new_school = school is None
    if new_school:
        school = School(
            name="S G G Z P High School", code="SGGZPHS-MAM", state_id=state.id, district_id=district.id,
            mandal_id=mandal.id, village="MAMIDIKUDURU", address="MAMIDIKUDURU", pincode="533247",
            school_type="Secondary", medium="Telugu / English", established_year=1962,
            home_content="Welcome to S G G Z P High School, Mamidikuduru. For decades our school has "
                         "nurtured students of Konaseema and stayed connected with its alumni.",
            headmaster_note="Our alumni are our pride. Please stay connected and support the next generation.")
        db.add(school)
        db.flush()

    users = {}
    for email, first, last, role, status in SAMPLE_USERS:
        u = db.scalar(select(User).where(User.email == email))
        if not u:
            u = User(email=email, password_hash=hash_password(_sample_password(role)), first_name=first, last_name=last,
                     role=role.value, status=status.value, is_active=True,
                     school_id=None if role in (Role.ADMIN, Role.MEO) else school.id,
                     district_id=district.id if role == Role.MEO else None,
                     mandal_id=mandal.id if role == Role.MEO else None)
            db.add(u)
        users[email] = u
    db.flush()
    # Older local databases: the sample MEO now belongs to a mandal, the sample head master has service dates
    meo_user = users["meo@district.edu.in"]
    if not meo_user.mandal_id:
        meo_user.district_id, meo_user.mandal_id = district.id, mandal.id
    hm_user = users["headmaster@ghshyd.edu.in"]
    hm_user.phone = hm_user.phone or "9848012345"
    hm_user.joining_date = hm_user.joining_date or date(2018, 6, 12)
    hm_user.service_date = hm_user.service_date or date(2004, 7, 1)

    if new_school:
        hm = users["headmaster@ghshyd.edu.in"]
        db.add_all([
            Staff(school_id=school.id, name="Smt. K. Padmavathi", designation="Mathematics Teacher",
                  qualification="M.Sc., B.Ed.", subject="Mathematics", experience_years=14),
            Staff(school_id=school.id, name="Sri P. Venkata Rao", designation="Physical Science Teacher",
                  qualification="M.Sc., B.Ed.", subject="Physical Science", experience_years=11),
            Facility(school_id=school.id, name="Science Laboratory", category="Lab", photos=[],
                     description="Well-equipped laboratory for Physics, Chemistry and Biology practicals."),
            Facility(school_id=school.id, name="Library", category="Library", photos=[],
                     description="Over 3,000 books and a quiet reading hall."),
            News(school_id=school.id, title="Students shine in District Science Fair", category="Achievement",
                 content="Our students won first prize at the district level science fair.",
                 is_featured=True, author_id=hm.id),
            News(school_id=school.id, title="Annual Day celebrations", category="Announcement",
                 content="Annual Day will be held next month. Alumni are cordially invited.", author_id=hm.id),
            News(school_id=school.id, title="Quiz competition results", category="Student Corner",
                 content="Congratulations to the winners of the inter-class quiz.", author_id=hm.id),
            Event(school_id=school.id, title="Alumni Meet", event_type="Alumni Meet", venue="School Auditorium",
                  description="Annual get-together of former students.", registration_limit=200,
                  event_date=utcnow() + timedelta(days=45), registration_deadline=utcnow() + timedelta(days=40),
                  created_by=hm.id),
            need1 := SchoolNeed(
                school_id=school.id,
                title="Computer Lab Upgrade",
                category="Technology & Computers",
                description="Need 10 refurbished desktops and networking equipment for high school digital literacy classes.",
                target_amount=150000.0,
                urgency="High",
                status="APPROVED",
                created_by=hm.id,
            ),
            SchoolNeed(
                school_id=school.id,
                title="Science Lab Experimental Kits",
                category="Lab Equipment",
                description="Physics and Chemistry lab apparatus for 9th and 10th standard practical demonstrations.",
                target_amount=45000.0,
                urgency="Medium",
                status="APPROVED",
                created_by=hm.id,
            ),
            SchoolNeed(
                school_id=school.id,
                title="Library Books for Competitive Exams",
                category="Books & Library",
                description="Reference materials, encyclopedias and foundation books for Olympiads and NTSE preparation.",
                target_amount=25000.0,
                urgency="Low",
                status="PENDING_MEO",
                created_by=hm.id,
            ),
            Donor(school_id=school.id, name="Sri G. Satyanarayana", year=2023,
                  support_type="Equipment & Smart Class",
                  contribution="Smart classroom equipment & projector",
                  amount=75000.0,
                  message="Proud to give back to my school and help students learn with modern technology.",
                  need=need1),
        ])
        for email, batch, occ, comp, loc in [
            ("alumni1@alumni.edu.in", 2005, "Software Engineer", "Tech Solutions Pvt Ltd", "Hyderabad"),
            ("alumni2@alumni.edu.in", 2010, "Doctor", "Government Hospital", "Amalapuram"),
        ]:
            db.add(AlumniProfile(user_id=users[email].id, school_id=school.id, batch_year=batch,
                                 class_studied="10th", occupation=occ, company=comp, location=loc,
                                 bio="Proud alumnus of S G G Z P High School.",
                                 show_contact_details=(email == "alumni1@alumni.edu.in"),
                                 allow_contact_requests=True))

        # Sample alumni service offerings
        a1 = users["alumni1@alumni.edu.in"]
        db.add(AlumniOffering(
            user_id=a1.id,
            school_id=school.id,
            offering_type="Mentoring",
            title="Career in Software Engineering & Tech Mentorship",
            description="Weekend mentorship sessions for 10th class students introducing coding basics, career paths in IT, and guidance for higher studies.",
            session_type="Online",
            target_audience="Class 9 & 10 Students",
            availability="Weekends (Saturdays 3 PM - 4 PM)",
            mentoring_plan="Bi-weekly 45-minute interactive sessions in the school computer lab under teacher supervision.",
            duration_hours="4 weeks (1 hr/week)",
            status="APPROVED",
            hm_notes="Approved. Teacher Smt. Padmavathi will coordinate student attendance in the lab.",
            disclaimer_signed=True,
            disclaimer_signed_at=utcnow() - timedelta(days=10),
            disclaimer_signature_name="Rajesh Kumar",
        ))
        a2 = users["alumni2@alumni.edu.in"]
        db.add(AlumniOffering(
            user_id=a2.id,
            school_id=school.id,
            offering_type="Guest Lecture",
            title="Health, Hygiene & Medical Career Pathways",
            description="Interactive talk covering personal hygiene, public health awareness, and how to prepare for NEET and careers in medicine.",
            session_type="In-Person",
            target_audience="All High School Students",
            availability="Second Saturday of next month",
            mentoring_plan="In-person presentation in the school auditorium with Q&A session.",
            duration_hours="2 hours",
            status="APPROVED",
            hm_notes="Approved for National Science Day celebration.",
            disclaimer_signed=True,
            disclaimer_signed_at=utcnow() - timedelta(days=5),
            disclaimer_signature_name="Dr. Sneha Latha",
        ))
    # A pending applicant with batch details, so the approvers' profile view can be demonstrated
    pend = users["pending.student@alumni.edu.in"]
    if not db.scalar(select(AlumniProfile).where(AlumniProfile.user_id == pend.id)):
        pend.phone = pend.phone or "9876543210"
        db.add(AlumniProfile(user_id=pend.id, school_id=school.id, batch_year=2019, class_studied="10th",
                             occupation="Studying Intermediate (MPC)", company="Government Junior College, Amalapuram",
                             contact_email="pavan.kalyan@example.com",
                             connect_reason="Would like to mentor juniors and join the alumni meet."))
    db.commit()
    logger.info("Sample data ready")


def copy_demo_uploads() -> None:
    """Copies the bundled sample images into the data volume (only if missing)."""
    src = os.environ.get("SAMPLE_UPLOADS_DIR", "/app/sample_uploads")
    if not os.path.isdir(src):
        return
    dst_base = os.path.abspath(settings.upload_dir)
    count = 0
    for folder in os.listdir(src):
        folder_src = os.path.join(src, folder)
        if not os.path.isdir(folder_src):
            continue
        folder_dst = os.path.join(dst_base, folder)
        os.makedirs(folder_dst, exist_ok=True)
        for name in os.listdir(folder_src):
            target = os.path.join(folder_dst, name)
            if not os.path.exists(target):
                shutil.copy2(os.path.join(folder_src, name), target)
                count += 1
    if count:
        logger.info("Copied %d bundled demo images into %s", count, dst_base)


def link_demo_images(db: Session) -> None:
    """Links the bundled demo images to the sample school's records.

    Only fills fields that are still empty, so it is safe to run on an existing
    database and never overwrites images uploaded by an administrator.
    """
    school = db.scalar(select(School).where(School.code == "SGGZPHS-MAM"))
    if not school:
        return

    def media(folder: str, filename: str) -> Optional[str]:
        url = f"/api/media/{folder}/{filename}"
        return url if storage.local_path(f"{folder}/{filename}") else None

    banner = media("schools", "23c9b94167484a0e8c34d3768ff481a5.png")
    logo = media("schools", "b15349f0408e4052bd2d69c9211b319e.png")
    hm_photo = media("schools", "5057fa58823448b1ac864eecdff57076.jpg")
    staff_photos = [media("staff", "73326788c426424e84ee36429ecea9a0.png"),
                    media("staff", "d418100f88494a599a9a4caa6fed5983.png")]
    facility_photos = [media("facilities", "f0fb63aede0a4b8686e9b09e00db1069.png"),
                       media("facilities", "c288d102487e412aa03508ce6394f708.png"),
                       media("facilities", "999924bacf2447c9adc9eb935b02ffe4.jpg"),
                       media("facilities", "999883072561479c97b95cd27e9d149f.jpg")]
    event_banner = media("events", "09fbabea512b4a0184a629d97617e3b9.png")
    profile_photos = [media("profiles", "1f9677c89f7144c0b03f8c8de8ff527f.png"),
                      media("profiles", "4e7f8070dd8c47b2abed08efe418dac2.png")]

    changed = False
    if banner and not school.banner_url:
        school.banner_url, changed = banner, True
    if logo and not school.logo_url:
        school.logo_url, changed = logo, True
    if hm_photo and not school.headmaster_photo_url:
        school.headmaster_photo_url, changed = hm_photo, True

    for idx, s in enumerate(db.scalars(select(Staff).where(Staff.school_id == school.id).order_by(Staff.id))):
        if idx < len(staff_photos) and staff_photos[idx] and not s.photo_url:
            s.photo_url, changed = staff_photos[idx], True

    facility_photos = [p for p in facility_photos if p]
    for idx, f in enumerate(db.scalars(select(Facility).where(Facility.school_id == school.id).order_by(Facility.id))):
        if not f.photos and facility_photos:
            f.photos = facility_photos[idx * 2:(idx + 1) * 2] or facility_photos[:1]
            changed = True

    news_pics = [p for p in facility_photos + [banner, event_banner] if p]
    for idx, n in enumerate(db.scalars(select(News).where(News.school_id == school.id).order_by(News.id))):
        pic = news_pics[idx % len(news_pics)] if news_pics else None
        if pic and not n.image_url:
            n.image_url, changed = pic, True

    for e in db.scalars(select(Event).where(Event.school_id == school.id)):
        if event_banner and not e.banner_url:
            e.banner_url, changed = event_banner, True

    for d in db.scalars(select(Donor).where(Donor.school_id == school.id)):
        if profile_photos[0] and not d.photo_url:
            d.photo_url, changed = profile_photos[0], True

    for idx, email in enumerate(["alumni1@alumni.edu.in", "alumni2@alumni.edu.in"]):
        u = db.scalar(select(User).where(User.email == email))
        if u and idx < len(profile_photos) and profile_photos[idx] and not u.photo_url:
            u.photo_url, changed = profile_photos[idx], True

    if changed:
        db.commit()
        logger.info("Demo images linked to sample records")


def run(db: Session) -> None:
    seed_locations(db)
    if settings.seed_sample_data:
        if settings.is_local or settings.allow_demo_data:
            seed_sample_data(db)
            try:
                copy_demo_uploads()
                link_demo_images(db)
            except Exception:
                logger.warning("Demo image setup failed", exc_info=True)
        else:
            logger.warning("SEED_SAMPLE_DATA ignored: set ALLOW_DEMO_DATA=true to seed demo data in production")
