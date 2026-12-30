# Student Alumni Portal — User Guide

1. [Introduction](#introduction)
2. [Roles and permissions](#roles-and-permissions)
3. [Signing in, registering and Google sign-in](#signing-in-registering-and-google-sign-in)
4. [Admin guide](#admin-guide)
5. [MEO guide](#meo-guide)
6. [Headmaster guide](#headmaster-guide)
7. [Student and alumni guide](#student-and-alumni-guide)
8. [FAQ](#faq)
9. [Sample journeys](#sample-journeys)

## Introduction

The portal manages school information, alumni networks and events at district level for **Andhra Pradesh**. Every
location drop-down (State → District → Mandal) is limited to Andhra Pradesh. The top menu changes with your role.

## Roles and permissions

| Capability | Admin | MEO | Headmaster | Student | Alumni |
|-----------|:---:|:---:|:---:|:---:|:---:|
| View pending registrations | all | own district/mandal | own school | – | – |
| Approve / reject registrations | directly | final approval | first approval | – | – |
| Create / edit / delete schools | ✔ | – | edit own school content only | – | – |
| Manage users, roles, activate/deactivate | ✔ | – | – | – | – |
| Post school needs | ✔ | ✔ | own school (to MEO) | view | view |
| Review / approve school needs | ✔ | own jurisdiction | – | – | – |
| Register donors & support against needs | ✔ | – | own school | view | view |
| Offer Mentoring, Guest Lectures, Sponsorships | ✔ | – | ✔ | view | ✔ (sign disclaimer) |
| Review & approve mentor offerings | ✔ | – | own school | – | – |
| System statistics | ✔ | district overview | school overview | – | – |
| Staff, facilities, news, events, donors, needs | any school | – | own school | view | view |
| Browse schools, alumni directory | ✔ | ✔ | ✔ | ✔ | ✔ |
| Register for events | – | – | – | ✔ | ✔ |
| Request alumni contact | – | – | – | ✔ | ✔ |
| Alumni profile + privacy, answer requests | – | – | – | ✔ | ✔ |
| Profile photo / personal profile | ✔ | ✔ | ✔ | ✔ | ✔ |

Sample logins for local testing are listed in the [README](../README.md#sample-users-local-only).

## Signing in, registering and Google sign-in

* **Login** — *Login* (top right), enter e-mail and password. Accounts that are pending, rejected or deactivated see a
  message instead of being signed in.
* **Login with Google** — click the Google button on the login page. If your Google e-mail already belongs to an
  account you are signed in; otherwise you are asked to choose your school and enter the approval workflow.
* **Forgot password** — *Forgot password?* on the login page; a reset link valid for one hour is e-mailed.
* **Change password** — *My name (top right)* → *Change password*.
* **Register** (students/alumni):
  1. Click **Register**.
  2. Choose **District → Mandal → School** (State is fixed to Andhra Pradesh).
  3. Enter first/last name, e-mail, password (8+ characters with letters and digits) and your **contact number**.
  4. Fill **Your batch details**: **last class studied** and **year passed out** (both required); optionally
     what you are doing now, where you are working/studying, a contact e-mail, and your reason for connecting back
     to the school. Then click **Register**. (With Google sign-in the same details are asked.)
  5. Wait for approval (below). Typically 1–3 business days. You appear in the alumni directory only once approved.

Approval workflow: **Pending** (waiting for the headmaster) → **Approved by headmaster** (waiting for the MEO) →
**Approved** (you can log in). A rejected registration deactivates the account; the reason is recorded.

## Admin guide

Menu: Dashboard · Schools · Alumni · Events · Manage School · Approvals · **Admin**.

### Statistics (Dashboard or Admin → Statistics)

Pending approvals, total/active/inactive users, schools, alumni profiles, users by role, registration status, and recent
activity.

### Registrations (Approvals)

* Tabs: *All pending*, *Awaiting headmaster*, *Awaiting MEO*, *Approved*, *Rejected*.
* **Approve** sets the final status *Approved* immediately; the user can log in.
* **Reject** asks for an optional reason and deactivates the account. A rejected person can be approved later.

### Schools (Admin → Schools)

* **Add school** — name, unique code, **District** and **Mandal** drop-downs (Andhra Pradesh only), optional village,
  address, pincode (6 digits), phone, e-mail, website, established year, type (Primary/Secondary/Higher Secondary),
  medium, logo and banner images. A school cannot be deleted while users or alumni belong to it.
* **Edit / Delete** from the list.

### Users (Admin → Users)

* Filter by role, status and name/e-mail; sort by date joined or name.
* **Create user** — any role. Headmasters/students/alumni need a school; MEOs need a district (mandal optional; leave
  empty for district-wide jurisdiction).
* **Edit Role** — change role, school, jurisdiction, name, phone.
* **Deactivate / Activate** — deactivated users cannot log in. You cannot deactivate or demote yourself.

### Locations (Admin → Locations)

Add missing districts or mandals of Andhra Pradesh; delete unused mandals.

### Audit log (Admin → Audit Log)

Every time someone views an alumnus's profile, who/when is recorded.

### Managing a school's content

*Manage School* → pick District/Mandal/School → same screens as the headmaster (below).

## MEO guide

* **Dashboard** — district overview: schools, total/approved students, registrations awaiting your approval, alumni.
* **Approvals** —
  * **Student Registrations**: Review registrations approved by headmasters in your mandal/district.
    * **Approve** → final status *Approved*; the student can log in.
    * **Reject** → enter the reason; the registration goes **back to the headmaster** (status *Pending*) for reconsideration.
  * **School Needs Review**: Review prioritized development requirements submitted by Head Masters in your mandal.
    * **Approve** → publishes the need to the school profile so alumni and community donors can view and support it.
    * **Reject** → records feedback/reason for the Head Master.
* **Head Masters** — Review and approve Head Master accounts created by administrators for schools in your mandal, or create Head Masters directly (auto-approved).

## Headmaster guide

Menu: Dashboard · Schools · Alumni · Events · **Manage School** · **Approvals**. The dashboard shows pending approvals,
staff, facilities, news and events counts.

### Approvals

*Approvals* → click **View profile** on an applicant to verify the details they gave (class, year passed out,
contact number and e-mail, what they do now, where they work, reason for connecting). You can **Approve** or
**Reject** directly from that dialog or from the list. The headmaster's approval passes the request to the MEO, who
sees the same profile; the MEO and admin can also view it. Reject asks for a reason; the student must register again.

### Manage School (tabs)

| Tab | What you can do |
|-----|-----------------|
| **School Settings** | Logo, banner, home page content (welcome message), headmaster's note, phone, e-mail, website, address, village, pincode, established year, school type, medium. Name, code and location can only be changed by an admin. |
| **Staff** | Add/edit/remove staff: name, designation, qualification, subject, experience, contact, **photo**. Removing keeps the record in history but hides it from the directory. |
| **Facilities** | Name, category (Lab, Library, Sports…), description and several **photos**. |
| **News** | Title, content, category (Achievement, Event, Announcement, **Student Corner**), image, *featured*, *published*. Unpublished drafts are visible only to you and admins. |
| **Events** | Title, type (Alumni Meet, Sports Day…), date/time, venue, registration limit and deadline, description, **banner**. Use **Registrations** on a row to see registrants and tick **Attended**. |
| **School Needs** | Post school development requirements (category, urgency, target budget, description). Needs go to the MEO for review and approval. Once fulfilled, mark them as fulfilled. |
| **Donors** | Register donor contributions: name, support type (Financial, Equipment, Books, Infrastructure, Sponsorship, In-Kind), amount, linked school need, contribution details, year, message, photo, contact. |
| **Offerings & Mentors** | Review service offerings submitted by alumni (Mentoring, Guest Lectures, Event Sponsorships). Verify the **signed Mentor Safety & Security Disclaimer**, session plan, availability, and click **Approve** (with optional coordinating teacher notes) or **Reject**. |

All approved items are visible to students and alumni on the school page.

## Student and alumni guide

### Dashboard and school pages

*Schools* lists schools filtered by District/Mandal/name. Open a school for tabs: **About School** (welcome, contacts, and an **HM Message** button that opens a page with the headmaster's picture and message),
**Staff**, **Facilities**, **News**, **Student Corner**, **Events**, **School Needs**, **Donors**, **Mentors & Offerings**, **Alumni** (filter by batch
year). School pages require an approved login.

### Offering Mentoring, Guest Lectures & Sponsorships

Alumni can give back to schools by offering educational sessions, mentorship, or event sponsorships:
1. Click **+ Offer Mentoring / Support** on any school page, or from **My Alumni Profile**.
2. Select offering type: **Mentoring**, **Guest Lecture**, **Event Sponsorship**, **Career Guidance**, or **Skill Workshop**.
3. Specify session format (**Online**, **In-Person**, **Hybrid**), target student class, estimated duration, availability, and session outline / mentoring plan.
4. **Digitally Sign Mentor Safety & Security Agreement**:
   - Review POCSO child safety rules (no unmonitored private 1-on-1 contact; school teacher present).
   - Agree that all presentation slides and syllabus materials must be approved by the Head Master.
   - Commit to non-commercial, ethical conduct.
   - Type your full legal name as digital signature.
5. Submit for Head Master review. Once approved, the offering appears on the school profile and you receive scheduling notes.

### Mentor Safety Policy

Read the comprehensive guidelines anytime at [/mentor-guidelines](/mentor-guidelines) or via the navigation bar.

### Alumni directory

*Alumni* → filter by school, batch year, name/occupation/company. Open a profile to see occupation, company, location,
bio and LinkedIn. **Contact details are hidden** unless the alumnus chose to show them or approved your request.

### Requesting contact

1. Open the alumnus's profile (only if *Allow contact requests* is on).
2. Type a message → **Request Contact**.
3. Track the request in *Contact Requests* → *Requests I sent*. Once approved, e-mail and phone appear on the profile.

### Events

*Events* (or a school's *Events* tab) → **Register**; **Cancel registration** if plans change. Details: date/time,
venue, participant count, deadline. A confirmation e-mail is sent when SMTP is configured. You can register for any number of
events.

### My Alumni Profile (students after graduation, and alumni)

Fill batch year, class studied, occupation, company, current location, bio, LinkedIn URL. **Privacy settings**:
*Show my contact details* and *Allow contact requests*. The page also lists **who viewed your profile**.

### Contact Requests (alumni)

*Contact Requests* → *Requests received* → **Approve** or **Deny**.

### My profile

Top-right name → edit name, phone, upload **profile photo**, change password.

## FAQ

**How long does approval take?** Typically 1–3 business days: headmaster first, then MEO.

**Can I hide my contact details?** Yes — *My Alumni Profile* → Privacy settings → untick *Show my contact details*.

**How do I request contact with another alumnus?** Open their profile and click *Request Contact*.

**Can I register for multiple events?** Yes.

**I forgot my password.** Use *Forgot password?* on the login page.

**Can the headmaster change registration status?** Only through Approve/Reject for their own school's *pending*
registrations. Final approval is by MEO or Admin.

**Who can edit facilities?** Only the school's headmaster (and admins).

**Can students see draft news?** No — only published articles.

**How are profile views audited?** Every view of someone else's alumni profile is logged; alumni can see their own
history and admins can see all views.

**Is Google login supported?** Yes — *Continue with Google* on the login/registration page (needs `GOOGLE_CLIENT_ID`
configured by the administrator).

## Sample journeys

**New student**: Register (school selected) → *Pending* → headmaster *Approve* → *Approved by headmaster* → MEO
*Approve* → *Approved* → login → browse school, alumni, events.

**Alumni event registration**: login → *Events* → *Register* → confirmation → organiser sees you under
*Manage School → Events → Registrations* and can mark attendance.

**Headmaster update**: login → *Manage School* → edit HM message/staff/facilities/news → students see the change at once.

## Support

Contact your school headmaster or district MEO, or e-mail support@schoolalumni.edu.in.
