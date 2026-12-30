import enum
from datetime import date, datetime, timezone
from typing import List, Optional

from sqlalchemy import (JSON, Boolean, Date, DateTime, Float, ForeignKey, Integer, String, Text,
                        UniqueConstraint)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class Role(str, enum.Enum):
    ADMIN = "ADMIN"
    MEO = "MEO"
    HEADMASTER = "HEADMASTER"
    STUDENT = "STUDENT"
    ALUMNI = "ALUMNI"


class RegStatus(str, enum.Enum):
    PENDING = "PENDING"
    APPROVED_BY_HEADMASTER = "APPROVED_BY_HEADMASTER"
    APPROVED = "APPROVED"  # final approval (MEO or Admin)
    REJECTED = "REJECTED"


class State(Base):
    __tablename__ = "states"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), unique=True)
    districts: Mapped[List["District"]] = relationship(back_populates="state")


class District(Base):
    __tablename__ = "districts"
    __table_args__ = (UniqueConstraint("state_id", "name"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    state_id: Mapped[int] = mapped_column(ForeignKey("states.id"))
    name: Mapped[str] = mapped_column(String(150))
    state: Mapped[State] = relationship(back_populates="districts")
    mandals: Mapped[List["Mandal"]] = relationship(back_populates="district")


class Mandal(Base):
    __tablename__ = "mandals"
    __table_args__ = (UniqueConstraint("district_id", "name"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    district_id: Mapped[int] = mapped_column(ForeignKey("districts.id"))
    name: Mapped[str] = mapped_column(String(150))
    district: Mapped[District] = relationship(back_populates="mandals")


class School(Base):
    __tablename__ = "schools"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(200))
    code: Mapped[str] = mapped_column(String(50), unique=True)
    state_id: Mapped[int] = mapped_column(ForeignKey("states.id"))
    district_id: Mapped[int] = mapped_column(ForeignKey("districts.id"))
    mandal_id: Mapped[int] = mapped_column(ForeignKey("mandals.id"))
    village: Mapped[Optional[str]] = mapped_column(String(150))
    address: Mapped[Optional[str]] = mapped_column(String(300))
    pincode: Mapped[Optional[str]] = mapped_column(String(10))
    phone: Mapped[Optional[str]] = mapped_column(String(30))
    email: Mapped[Optional[str]] = mapped_column(String(200))
    website: Mapped[Optional[str]] = mapped_column(String(300))
    established_year: Mapped[Optional[int]] = mapped_column(Integer)
    school_type: Mapped[Optional[str]] = mapped_column(String(50))
    medium: Mapped[Optional[str]] = mapped_column(String(50))
    home_content: Mapped[Optional[str]] = mapped_column(Text)
    headmaster_note: Mapped[Optional[str]] = mapped_column(Text)
    headmaster_photo_url: Mapped[Optional[str]] = mapped_column(String(500))
    logo_url: Mapped[Optional[str]] = mapped_column(String(500))
    banner_url: Mapped[Optional[str]] = mapped_column(String(500))
    # Visible to students/alumni only once APPROVED (by the MEO of the mandal, or an admin)
    status: Mapped[str] = mapped_column(String(20), default=RegStatus.APPROVED.value,
                                        server_default=RegStatus.APPROVED.value)
    rejection_reason: Mapped[Optional[str]] = mapped_column(String(500))
    created_by: Mapped[Optional[int]] = mapped_column(Integer)  # user id; plain column avoids a schools<->users FK cycle
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

    district: Mapped[District] = relationship()
    mandal: Mapped[Mandal] = relationship()
    staff: Mapped[List["Staff"]] = relationship(cascade="all, delete-orphan")
    facilities: Mapped[List["Facility"]] = relationship(cascade="all, delete-orphan")
    news: Mapped[List["News"]] = relationship(cascade="all, delete-orphan")
    events: Mapped[List["Event"]] = relationship(cascade="all, delete-orphan")
    donors: Mapped[List["Donor"]] = relationship(cascade="all, delete-orphan")
    needs: Mapped[List["SchoolNeed"]] = relationship(cascade="all, delete-orphan")
    offerings: Mapped[List["AlumniOffering"]] = relationship(cascade="all, delete-orphan")

    @property
    def district_name(self) -> str:
        return self.district.name

    @property
    def mandal_name(self) -> str:
        return self.mandal.name


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(254), unique=True, index=True)
    password_hash: Mapped[Optional[str]] = mapped_column(String(200))
    google_sub: Mapped[Optional[str]] = mapped_column(String(100), unique=True)
    first_name: Mapped[str] = mapped_column(String(100))
    last_name: Mapped[str] = mapped_column(String(100), default="")
    phone: Mapped[Optional[str]] = mapped_column(String(30))
    photo_url: Mapped[Optional[str]] = mapped_column(String(500))
    role: Mapped[str] = mapped_column(String(20), default=Role.STUDENT.value)
    status: Mapped[str] = mapped_column(String(30), default=RegStatus.PENDING.value)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    rejection_reason: Mapped[Optional[str]] = mapped_column(String(500))
    school_id: Mapped[Optional[int]] = mapped_column(ForeignKey("schools.id"))
    # MEO jurisdiction
    district_id: Mapped[Optional[int]] = mapped_column(ForeignKey("districts.id"))
    mandal_id: Mapped[Optional[int]] = mapped_column(ForeignKey("mandals.id"))
    # Head master service details
    joining_date: Mapped[Optional[date]] = mapped_column(Date)  # date of joining this school
    service_date: Mapped[Optional[date]] = mapped_column(Date)  # date of joining service
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

    school: Mapped[Optional[School]] = relationship(foreign_keys=[school_id])

    @property
    def school_name(self) -> Optional[str]:
        return self.school.name if self.school else None


class Staff(Base):
    __tablename__ = "staff"
    id: Mapped[int] = mapped_column(primary_key=True)
    school_id: Mapped[int] = mapped_column(ForeignKey("schools.id"))
    name: Mapped[str] = mapped_column(String(200))
    designation: Mapped[str] = mapped_column(String(150))
    qualification: Mapped[Optional[str]] = mapped_column(String(200))
    subject: Mapped[Optional[str]] = mapped_column(String(100))
    experience_years: Mapped[Optional[int]] = mapped_column(Integer)
    phone: Mapped[Optional[str]] = mapped_column(String(30))
    email: Mapped[Optional[str]] = mapped_column(String(200))
    photo_url: Mapped[Optional[str]] = mapped_column(String(500))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)  # soft delete keeps history


class Facility(Base):
    __tablename__ = "facilities"
    id: Mapped[int] = mapped_column(primary_key=True)
    school_id: Mapped[int] = mapped_column(ForeignKey("schools.id"))
    name: Mapped[str] = mapped_column(String(200))
    description: Mapped[Optional[str]] = mapped_column(Text)
    category: Mapped[Optional[str]] = mapped_column(String(50))
    photos: Mapped[Optional[list]] = mapped_column(JSON, default=list)


class News(Base):
    __tablename__ = "news"
    id: Mapped[int] = mapped_column(primary_key=True)
    school_id: Mapped[int] = mapped_column(ForeignKey("schools.id"))
    title: Mapped[str] = mapped_column(String(250))
    content: Mapped[str] = mapped_column(Text)
    category: Mapped[str] = mapped_column(String(50), default="Announcement")
    image_url: Mapped[Optional[str]] = mapped_column(String(500))
    is_featured: Mapped[bool] = mapped_column(Boolean, default=False)
    is_published: Mapped[bool] = mapped_column(Boolean, default=True)
    author_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class Event(Base):
    __tablename__ = "events"
    id: Mapped[int] = mapped_column(primary_key=True)
    school_id: Mapped[int] = mapped_column(ForeignKey("schools.id"))
    title: Mapped[str] = mapped_column(String(250))
    description: Mapped[Optional[str]] = mapped_column(Text)
    event_date: Mapped[datetime] = mapped_column(DateTime)
    venue: Mapped[Optional[str]] = mapped_column(String(250))
    event_type: Mapped[Optional[str]] = mapped_column(String(50))
    registration_limit: Mapped[Optional[int]] = mapped_column(Integer)
    registration_deadline: Mapped[Optional[datetime]] = mapped_column(DateTime)
    banner_url: Mapped[Optional[str]] = mapped_column(String(500))
    created_by: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    registrations: Mapped[List["EventRegistration"]] = relationship(cascade="all, delete-orphan")


class EventRegistration(Base):
    __tablename__ = "event_registrations"
    __table_args__ = (UniqueConstraint("event_id", "user_id"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    event_id: Mapped[int] = mapped_column(ForeignKey("events.id"))
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    attended: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    user: Mapped[User] = relationship()


class SchoolNeed(Base):
    __tablename__ = "school_needs"
    id: Mapped[int] = mapped_column(primary_key=True)
    school_id: Mapped[int] = mapped_column(ForeignKey("schools.id"))
    title: Mapped[str] = mapped_column(String(150))
    category: Mapped[str] = mapped_column(String(50), default="Infrastructure")
    description: Mapped[str] = mapped_column(Text)
    target_amount: Mapped[Optional[float]] = mapped_column(Float)
    urgency: Mapped[str] = mapped_column(String(20), default="Medium")  # Low, Medium, High, Critical
    status: Mapped[str] = mapped_column(String(30), default="PENDING_MEO")  # PENDING_MEO, APPROVED, REJECTED, FULFILLED, CLOSED
    rejection_reason: Mapped[Optional[str]] = mapped_column(String(500))
    created_by: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)

    school: Mapped["School"] = relationship(back_populates="needs")
    donors: Mapped[List["Donor"]] = relationship(back_populates="need")
    offerings: Mapped[List["AlumniOffering"]] = relationship(back_populates="need")

    @property
    def school_name(self) -> str:
        return self.school.name if self.school else ""


class Donor(Base):
    __tablename__ = "donors"
    id: Mapped[int] = mapped_column(primary_key=True)
    school_id: Mapped[int] = mapped_column(ForeignKey("schools.id"))
    need_id: Mapped[Optional[int]] = mapped_column(ForeignKey("school_needs.id"))
    name: Mapped[str] = mapped_column(String(200))
    support_type: Mapped[Optional[str]] = mapped_column(String(100))  # Financial, Equipment, Books, Infrastructure, Sponsorship, In-Kind
    contribution: Mapped[Optional[str]] = mapped_column(String(300))
    amount: Mapped[Optional[float]] = mapped_column(Float)
    message: Mapped[Optional[str]] = mapped_column(Text)
    year: Mapped[Optional[int]] = mapped_column(Integer)
    photo_url: Mapped[Optional[str]] = mapped_column(String(500))
    donor_contact: Mapped[Optional[str]] = mapped_column(String(200))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

    need: Mapped[Optional[SchoolNeed]] = relationship(back_populates="donors")

    @property
    def need_title(self) -> Optional[str]:
        return self.need.title if self.need else None


class AlumniOffering(Base):
    __tablename__ = "alumni_offerings"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    school_id: Mapped[int] = mapped_column(ForeignKey("schools.id"))
    need_id: Mapped[Optional[int]] = mapped_column(ForeignKey("school_needs.id"))
    offering_type: Mapped[str] = mapped_column(String(50))  # Mentoring, Guest Lecture, Event Sponsorship, Career Guidance, Skill Workshop, Other
    title: Mapped[str] = mapped_column(String(150))
    description: Mapped[str] = mapped_column(Text)
    session_type: Mapped[str] = mapped_column(String(30), default="Online")  # Online, In-Person, Hybrid
    target_audience: Mapped[Optional[str]] = mapped_column(String(100))
    availability: Mapped[str] = mapped_column(String(200))
    mentoring_plan: Mapped[Optional[str]] = mapped_column(Text)
    duration_hours: Mapped[Optional[str]] = mapped_column(String(50))
    status: Mapped[str] = mapped_column(String(30), default="PENDING_REVIEW")  # PENDING_REVIEW, APPROVED, REJECTED, COMPLETED
    hm_notes: Mapped[Optional[str]] = mapped_column(Text)
    rejection_reason: Mapped[Optional[str]] = mapped_column(String(500))
    disclaimer_signed: Mapped[bool] = mapped_column(Boolean, default=False)
    disclaimer_signed_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    disclaimer_signature_name: Mapped[Optional[str]] = mapped_column(String(100))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)

    user: Mapped["User"] = relationship()
    school: Mapped["School"] = relationship(back_populates="offerings")
    need: Mapped[Optional[SchoolNeed]] = relationship(back_populates="offerings")

    @property
    def user_name(self) -> str:
        return f"{self.user.first_name} {self.user.last_name}".strip() if self.user else ""

    @property
    def user_email(self) -> str:
        return self.user.email if self.user else ""

    @property
    def user_phone(self) -> Optional[str]:
        return self.user.phone if self.user else None

    @property
    def school_name(self) -> str:
        return self.school.name if self.school else ""

    @property
    def need_title(self) -> Optional[str]:
        return self.need.title if self.need else None


class AlumniProfile(Base):
    __tablename__ = "alumni_profiles"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), unique=True)
    school_id: Mapped[int] = mapped_column(ForeignKey("schools.id"))
    batch_year: Mapped[Optional[int]] = mapped_column(Integer)
    class_studied: Mapped[Optional[str]] = mapped_column(String(50))
    occupation: Mapped[Optional[str]] = mapped_column(String(150))
    company: Mapped[Optional[str]] = mapped_column(String(150))
    location: Mapped[Optional[str]] = mapped_column(String(150))
    bio: Mapped[Optional[str]] = mapped_column(Text)
    linkedin_url: Mapped[Optional[str]] = mapped_column(String(300))
    contact_email: Mapped[Optional[str]] = mapped_column(String(254))  # optional e-mail given at registration
    connect_reason: Mapped[Optional[str]] = mapped_column(Text)  # why the person wants to reconnect with the school
    show_contact_details: Mapped[bool] = mapped_column(Boolean, default=False)
    allow_contact_requests: Mapped[bool] = mapped_column(Boolean, default=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)
    user: Mapped[User] = relationship()
    school: Mapped[School] = relationship()


class ContactRequest(Base):
    __tablename__ = "contact_requests"
    id: Mapped[int] = mapped_column(primary_key=True)
    requester_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    alumni_id: Mapped[int] = mapped_column(ForeignKey("alumni_profiles.id"))
    message: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(20), default="PENDING")  # PENDING/APPROVED/DENIED
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    responded_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    requester: Mapped[User] = relationship()
    alumni: Mapped[AlumniProfile] = relationship()


class ProfileViewLog(Base):
    __tablename__ = "profile_view_logs"
    id: Mapped[int] = mapped_column(primary_key=True)
    alumni_id: Mapped[int] = mapped_column(ForeignKey("alumni_profiles.id"), index=True)
    viewer_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    viewed_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    viewer: Mapped[User] = relationship()
    alumni: Mapped[AlumniProfile] = relationship()


class PasswordResetToken(Base):
    __tablename__ = "password_reset_tokens"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime)
    used: Mapped[bool] = mapped_column(Boolean, default=False)
