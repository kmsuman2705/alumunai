from datetime import date, datetime
from typing import List, Optional

from pydantic import AfterValidator, BaseModel, ConfigDict, EmailStr, Field
from typing_extensions import Annotated


def _check_media(v: Optional[str]) -> Optional[str]:
    if v in (None, ""):
        return None
    if not v.startswith("/api/media/") or ".." in v:
        raise ValueError("Invalid image URL; upload the image first")
    return v


def _check_http(v: Optional[str]) -> Optional[str]:
    if v in (None, ""):
        return None
    if not (v.startswith("https://") or v.startswith("http://")):
        raise ValueError("URL must start with http:// or https://")
    return v


MediaUrl = Annotated[Optional[str], AfterValidator(_check_media)]
WebUrl = Annotated[Optional[str], AfterValidator(_check_http)]
MediaStr = Annotated[str, AfterValidator(_check_media)]


def _check_password(v: str) -> str:
    if len(v) < 8 or not any(c.isalpha() for c in v) or not any(c.isdigit() for c in v):
        raise ValueError("Password must be at least 8 characters and contain a letter and a digit")
    return v


Password = Annotated[str, Field(max_length=72), AfterValidator(_check_password)]


class ORM(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# ---------- auth / users ----------
PHONE_PATTERN = r"^[0-9+()\- ]{7,20}$"


class RegisterIn(BaseModel):
    email: EmailStr
    password: Password
    first_name: str = Field(min_length=1, max_length=100)
    last_name: str = Field(default="", max_length=100)
    phone: str = Field(pattern=PHONE_PATTERN)  # contact number (required)
    school_id: int
    role: str = Field(default="STUDENT", pattern="^(STUDENT|ALUMNI)$")
    # batch details
    class_studied: str = Field(min_length=1, max_length=50)  # last class studied
    batch_year: int = Field(ge=1950, le=2100)  # year passed out
    occupation: Optional[str] = Field(default=None, max_length=150)  # what he/she is doing now
    company: Optional[str] = Field(default=None, max_length=150)  # where working
    contact_email: Optional[EmailStr] = None
    connect_reason: Optional[str] = Field(default=None, max_length=1000)


class LoginIn(BaseModel):
    email: EmailStr
    password: str = Field(max_length=200)


class GoogleIn(BaseModel):
    credential: str = Field(max_length=4096)
    school_id: Optional[int] = None
    role: str = Field(default="STUDENT", pattern="^(STUDENT|ALUMNI)$")
    # Required only when a new account is created (the first call carries just the credential)
    phone: Optional[str] = Field(default=None, pattern=PHONE_PATTERN)
    class_studied: Optional[str] = Field(default=None, min_length=1, max_length=50)
    batch_year: Optional[int] = Field(default=None, ge=1950, le=2100)
    occupation: Optional[str] = Field(default=None, max_length=150)
    company: Optional[str] = Field(default=None, max_length=150)
    contact_email: Optional[EmailStr] = None
    connect_reason: Optional[str] = Field(default=None, max_length=1000)


class ChangePasswordIn(BaseModel):
    current_password: str = Field(max_length=200)
    new_password: Password


class ForgotIn(BaseModel):
    email: EmailStr


class ResetIn(BaseModel):
    token: str = Field(max_length=200)
    new_password: Password


class UserOut(ORM):
    id: int
    email: str
    first_name: str
    last_name: str
    phone: Optional[str] = None
    photo_url: Optional[str] = None
    role: str
    status: str
    is_active: bool
    school_id: Optional[int] = None
    school_name: Optional[str] = None
    district_id: Optional[int] = None
    mandal_id: Optional[int] = None
    joining_date: Optional[date] = None
    service_date: Optional[date] = None
    rejection_reason: Optional[str] = None
    created_at: datetime


class HeadmasterOut(UserOut):
    mandal_name: Optional[str] = None
    district_name: Optional[str] = None


class HeadmasterCreate(BaseModel):
    email: EmailStr
    password: Password
    first_name: str = Field(min_length=1, max_length=100)
    last_name: str = Field(default="", max_length=100)
    phone: str = Field(pattern=PHONE_PATTERN)
    school_id: int
    joining_date: Optional[date] = None  # date of joining this school
    service_date: Optional[date] = None  # date of joining service


class HeadmasterUpdate(BaseModel):
    first_name: Optional[str] = Field(default=None, min_length=1, max_length=100)
    last_name: Optional[str] = Field(default=None, max_length=100)
    phone: Optional[str] = Field(default=None, pattern=PHONE_PATTERN)
    school_id: Optional[int] = None
    joining_date: Optional[date] = None
    service_date: Optional[date] = None
    is_active: Optional[bool] = None


class RegistrationDetailOut(UserOut):
    """Applicant profile shown to headmaster / MEO / admin when verifying a registration."""
    class_studied: Optional[str] = None
    batch_year: Optional[int] = None
    occupation: Optional[str] = None
    company: Optional[str] = None
    contact_email: Optional[str] = None
    connect_reason: Optional[str] = None


class ProfileUpdate(BaseModel):
    first_name: Optional[str] = Field(default=None, min_length=1, max_length=100)
    last_name: Optional[str] = Field(default=None, max_length=100)
    phone: Optional[str] = Field(default=None, max_length=30)
    photo_url: MediaUrl = None


class AdminUserCreate(BaseModel):
    email: EmailStr
    password: Password
    first_name: str = Field(min_length=1, max_length=100)
    last_name: str = Field(default="", max_length=100)
    phone: Optional[str] = Field(default=None, max_length=30)
    role: str = Field(pattern="^(ADMIN|MEO|HEADMASTER|STUDENT|ALUMNI)$")
    school_id: Optional[int] = None
    district_id: Optional[int] = None
    mandal_id: Optional[int] = None


class AdminUserUpdate(BaseModel):
    first_name: Optional[str] = Field(default=None, min_length=1, max_length=100)
    last_name: Optional[str] = Field(default=None, max_length=100)
    phone: Optional[str] = Field(default=None, max_length=30)
    role: Optional[str] = Field(default=None, pattern="^(ADMIN|MEO|HEADMASTER|STUDENT|ALUMNI)$")
    is_active: Optional[bool] = None
    school_id: Optional[int] = None
    district_id: Optional[int] = None
    mandal_id: Optional[int] = None


class RejectIn(BaseModel):
    reason: Optional[str] = Field(default=None, max_length=500)


# ---------- locations ----------
class StateOut(ORM):
    id: int
    name: str


class DistrictOut(ORM):
    id: int
    state_id: int
    name: str


class MandalOut(ORM):
    id: int
    district_id: int
    name: str


class NameIn(BaseModel):
    name: str = Field(min_length=2, max_length=150)


class MandalIn(NameIn):
    district_id: int


# ---------- schools ----------
class SchoolBase(BaseModel):
    village: Optional[str] = Field(default=None, max_length=150)
    address: Optional[str] = Field(default=None, max_length=300)
    pincode: Optional[str] = Field(default=None, pattern=r"^\d{6}$")
    phone: Optional[str] = Field(default=None, max_length=30)
    email: Optional[EmailStr] = None
    website: WebUrl = None
    established_year: Optional[int] = Field(default=None, ge=1800, le=2100)
    school_type: Optional[str] = Field(default=None, max_length=50)
    medium: Optional[str] = Field(default=None, max_length=50)
    home_content: Optional[str] = None
    headmaster_note: Optional[str] = None
    headmaster_photo_url: MediaUrl = None
    logo_url: MediaUrl = None
    banner_url: MediaUrl = None


class SchoolCreate(SchoolBase):
    name: str = Field(min_length=2, max_length=200)
    code: str = Field(min_length=2, max_length=50)
    district_id: int
    mandal_id: int


class SchoolUpdate(SchoolBase):
    name: Optional[str] = Field(default=None, min_length=2, max_length=200)
    code: Optional[str] = Field(default=None, min_length=2, max_length=50)
    district_id: Optional[int] = None
    mandal_id: Optional[int] = None


class SchoolOut(ORM):
    id: int
    name: str
    code: str
    state_id: int
    district_id: int
    mandal_id: int
    district_name: Optional[str] = None
    mandal_name: Optional[str] = None
    village: Optional[str] = None
    address: Optional[str] = None
    pincode: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    website: Optional[str] = None
    established_year: Optional[int] = None
    school_type: Optional[str] = None
    medium: Optional[str] = None
    home_content: Optional[str] = None
    headmaster_note: Optional[str] = None
    headmaster_photo_url: Optional[str] = None
    logo_url: Optional[str] = None
    banner_url: Optional[str] = None
    status: str = "APPROVED"
    rejection_reason: Optional[str] = None
    # The head master mapped to this school
    headmaster_id: Optional[int] = None
    headmaster_name: Optional[str] = None
    headmaster_status: Optional[str] = None


class HmMessageOut(BaseModel):
    school_id: int
    school_name: str
    headmaster_name: Optional[str] = None
    headmaster_photo_url: Optional[str] = None
    message: Optional[str] = None


# ---------- school content ----------
class StaffIn(BaseModel):
    school_id: Optional[int] = None
    name: str = Field(min_length=1, max_length=200)
    designation: str = Field(min_length=1, max_length=150)
    qualification: Optional[str] = Field(default=None, max_length=200)
    subject: Optional[str] = Field(default=None, max_length=100)
    experience_years: Optional[int] = Field(default=None, ge=0, le=60)
    phone: Optional[str] = Field(default=None, max_length=30)
    email: Optional[EmailStr] = None
    photo_url: MediaUrl = None


class StaffOut(ORM):
    id: int
    school_id: int
    name: str
    designation: str
    qualification: Optional[str] = None
    subject: Optional[str] = None
    experience_years: Optional[int] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    photo_url: Optional[str] = None


class FacilityIn(BaseModel):
    school_id: Optional[int] = None
    name: str = Field(min_length=1, max_length=200)
    description: Optional[str] = None
    category: Optional[str] = Field(default=None, max_length=50)
    photos: List[MediaStr] = Field(default_factory=list, max_length=10)


class FacilityOut(ORM):
    id: int
    school_id: int
    name: str
    description: Optional[str] = None
    category: Optional[str] = None
    photos: List[str] = []


class NewsIn(BaseModel):
    school_id: Optional[int] = None
    title: str = Field(min_length=1, max_length=250)
    content: str = Field(min_length=1)
    category: str = Field(default="Announcement", max_length=50)
    image_url: MediaUrl = None
    is_featured: bool = False
    is_published: bool = True


class NewsOut(ORM):
    id: int
    school_id: int
    title: str
    content: str
    category: str
    image_url: Optional[str] = None
    is_featured: bool
    is_published: bool
    created_at: datetime


class EventIn(BaseModel):
    school_id: Optional[int] = None
    title: str = Field(min_length=1, max_length=250)
    description: Optional[str] = None
    event_date: datetime
    venue: Optional[str] = Field(default=None, max_length=250)
    event_type: Optional[str] = Field(default=None, max_length=50)
    registration_limit: Optional[int] = Field(default=None, ge=1)
    registration_deadline: Optional[datetime] = None
    banner_url: MediaUrl = None


class EventOut(ORM):
    id: int
    school_id: int
    title: str
    description: Optional[str] = None
    event_date: datetime
    venue: Optional[str] = None
    event_type: Optional[str] = None
    registration_limit: Optional[int] = None
    registration_deadline: Optional[datetime] = None
    banner_url: Optional[str] = None
    registration_count: int = 0
    is_registered: bool = False


class EventRegOut(BaseModel):
    id: int
    user_id: int
    name: str
    email: str
    attended: bool
    created_at: datetime


class AttendanceIn(BaseModel):
    attended: bool


class DonorIn(BaseModel):
    school_id: Optional[int] = None
    need_id: Optional[int] = None
    name: str = Field(min_length=1, max_length=200)
    support_type: Optional[str] = Field(default=None, max_length=100)
    contribution: Optional[str] = Field(default=None, max_length=300)
    amount: Optional[float] = Field(default=None, ge=0)
    message: Optional[str] = None
    year: Optional[int] = Field(default=None, ge=1900, le=2100)
    photo_url: MediaUrl = None
    donor_contact: Optional[str] = Field(default=None, max_length=200)


class DonorOut(ORM):
    id: int
    school_id: int
    need_id: Optional[int] = None
    need_title: Optional[str] = None
    name: str
    support_type: Optional[str] = None
    contribution: Optional[str] = None
    amount: Optional[float] = None
    message: Optional[str] = None
    year: Optional[int] = None
    photo_url: Optional[str] = None
    donor_contact: Optional[str] = None
    created_at: Optional[datetime] = None


# ---------- school needs ----------
class NeedIn(BaseModel):
    school_id: Optional[int] = None
    title: str = Field(min_length=1, max_length=150)
    category: str = Field(default="Infrastructure", max_length=50)
    description: str = Field(min_length=1)
    target_amount: Optional[float] = Field(default=None, ge=0)
    urgency: str = Field(default="Medium", max_length=20)
    status: Optional[str] = Field(default=None, max_length=30)


class NeedRejectIn(BaseModel):
    reason: Optional[str] = Field(default=None, max_length=500)


class NeedOut(ORM):
    id: int
    school_id: int
    school_name: Optional[str] = None
    title: str
    category: str
    description: str
    target_amount: Optional[float] = None
    urgency: str
    status: str
    rejection_reason: Optional[str] = None
    created_by: Optional[int] = None
    created_at: datetime
    updated_at: datetime
    donor_count: Optional[int] = 0
    offering_count: Optional[int] = 0


# ---------- alumni offerings ----------
class OfferingIn(BaseModel):
    school_id: int
    need_id: Optional[int] = None
    offering_type: str = Field(min_length=1, max_length=50)
    title: str = Field(min_length=1, max_length=150)
    description: str = Field(min_length=1)
    session_type: str = Field(default="Online", max_length=30)
    target_audience: Optional[str] = Field(default=None, max_length=100)
    availability: str = Field(min_length=1, max_length=200)
    mentoring_plan: Optional[str] = Field(default=None)
    duration_hours: Optional[str] = Field(default=None, max_length=50)
    disclaimer_signed: bool = Field(default=False)
    disclaimer_signature_name: Optional[str] = Field(default=None, max_length=100)


class OfferingReviewIn(BaseModel):
    hm_notes: Optional[str] = Field(default=None)
    rejection_reason: Optional[str] = Field(default=None, max_length=500)


class OfferingOut(ORM):
    id: int
    user_id: int
    user_name: Optional[str] = None
    user_email: Optional[str] = None
    user_phone: Optional[str] = None
    school_id: int
    school_name: Optional[str] = None
    need_id: Optional[int] = None
    need_title: Optional[str] = None
    offering_type: str
    title: str
    description: str
    session_type: str
    target_audience: Optional[str] = None
    availability: str
    mentoring_plan: Optional[str] = None
    duration_hours: Optional[str] = None
    status: str
    hm_notes: Optional[str] = None
    rejection_reason: Optional[str] = None
    disclaimer_signed: bool
    disclaimer_signed_at: Optional[datetime] = None
    disclaimer_signature_name: Optional[str] = None
    created_at: datetime
    updated_at: datetime


# ---------- alumni ----------
class AlumniIn(BaseModel):
    school_id: Optional[int] = None
    batch_year: Optional[int] = Field(default=None, ge=1950, le=2100)
    class_studied: Optional[str] = Field(default=None, max_length=50)
    occupation: Optional[str] = Field(default=None, max_length=150)
    company: Optional[str] = Field(default=None, max_length=150)
    location: Optional[str] = Field(default=None, max_length=150)
    bio: Optional[str] = None
    linkedin_url: WebUrl = None
    contact_email: Optional[EmailStr] = None
    connect_reason: Optional[str] = Field(default=None, max_length=1000)
    show_contact_details: bool = False
    allow_contact_requests: bool = True


class AlumniOut(BaseModel):
    id: int
    user_id: int
    name: str
    photo_url: Optional[str] = None
    school_id: int
    school_name: str
    batch_year: Optional[int] = None
    class_studied: Optional[str] = None
    occupation: Optional[str] = None
    company: Optional[str] = None
    location: Optional[str] = None
    bio: Optional[str] = None
    linkedin_url: Optional[str] = None
    show_contact_details: bool = False
    allow_contact_requests: bool = True
    connect_reason: Optional[str] = None  # only returned to the owner

    # Only populated when the owner allows it or a contact request was approved
    contact_email: Optional[str] = None
    contact_phone: Optional[str] = None
    contact_visible: bool = False
    my_request_status: Optional[str] = None
    is_me: bool = False


class ContactRequestIn(BaseModel):
    message: str = Field(min_length=1, max_length=1000)


class ContactRespondIn(BaseModel):
    approve: bool


class ContactRequestOut(BaseModel):
    id: int
    alumni_id: int
    requester_name: str
    alumni_name: str
    message: str
    status: str
    created_at: datetime
    responded_at: Optional[datetime] = None


class ViewLogOut(BaseModel):
    id: int
    alumni_id: int
    alumni_name: str
    viewer_id: int
    viewer_name: str
    viewer_role: str
    viewed_at: datetime
