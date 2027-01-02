# Student Alumni Portal — District Level Management System

React (Vite) front end + FastAPI back end for managing schools, alumni networks and events in
**Andhra Pradesh** (State → District → Mandal drop-downs are limited to Andhra Pradesh).

| Layer | Technology |
|-------|-----------|
| Front end | React 19, React Router, Vite, Google Identity Services (`@react-oauth/google`) |
| Back end | FastAPI, SQLAlchemy 2, Pydantic 2, JWT in an HttpOnly cookie, bcrypt |
| Database | **SQLite** locally (zero setup) · **PostgreSQL / Amazon RDS** on AWS |
| Images | Local disk (`backend/data/uploads`), **Amazon S3**, or both (`STORAGE_BACKEND=local\|s3\|both`) |
| Auth | Email + password, **Google (Gmail) sign-in**, password reset, role based access control |

Documentation

* [User guide for every role](docs/USER_GUIDE.md)
* [Deploying on AWS Lightsail with Docker Compose (single server)](docs/DEPLOY_LIGHTSAIL.md)
* [Deploying on AWS (S3 + CloudFront + ECS Fargate + RDS)](docs/DEPLOY_AWS.md)

## Deploy on AWS Lightsail (Docker Compose)

Single VM, Nginx (HTTPS + React) + FastAPI, SQLite and uploads on a persistent volume. One command does
everything — generates `.env` with random secrets, configures the domain's DNS, builds/starts containers,
issues HTTPS and creates the first admin:

```bash
./scripts/setup_lightsail.sh schoolalumuni.suwebsolutions.com   # default domain if omitted
```

Or step by step:

```bash
cp .env.deploy.example .env      # set DOMAIN, SECRET_KEY, FRONTEND_URL, ADMIN_PASSWORD
./scripts/deploy.sh up           # docker compose build && docker compose up -d
./scripts/init_ssl.sh            # first Let's Encrypt certificate
./scripts/create_admin.sh admin@yourdomain.org
./scripts/deploy.sh down         # stop containers (data is kept)
```

The Lightsail setup also seeds a demo school with images/banners and sample users by default
(`SEED_SAMPLE_DATA=true`, `ALLOW_DEMO_DATA=true`); set both to `false` for a clean production database.
See [docs/DEPLOY_LIGHTSAIL.md](docs/DEPLOY_LIGHTSAIL.md) for the full Lightsail setup.

## Features by role

| Role | Main capabilities |
|------|------------------|
| **Admin** | Statistics dashboard, approve/reject any registration, create/edit/delete schools, create users, change roles, activate/deactivate accounts, manage Andhra Pradesh districts/mandals, alumni profile-view audit log, manage any school's content, review & approve school needs and mentor offerings |
| **MEO** | Final approval of headmaster-approved registrations (reject sends it back to the headmaster), review and approve/reject school needs posted by Headmasters, district overview statistics |
| **Headmaster** | School settings/home page/headmaster note/logo/banner, staff, facilities, news (incl. Student Corner), events + attendance, post school needs, register donors & track support against needs, review and approve alumni mentoring & service offerings, approve/reject student registrations of the school |
| **Student** | Register (school chosen from District → Mandal → School drop-downs), browse school information, school needs & donors, alumni directory, event registration, contact requests, own profile + photo |
| **Alumni** | Alumni profile with privacy controls, offer services (Mentoring, Guest Lectures, Event Sponsorships) with digitally signed safety & content review disclaimer, track status of submitted offerings, approve/deny contact requests, see who viewed the profile, event registration |

Registration workflow: `PENDING → APPROVED_BY_HEADMASTER → APPROVED` (final approval by MEO or Admin) or `REJECTED`.
Only `APPROVED` active accounts can sign in.

## Run locally

Prerequisites: **Python 3.11+**, **Node.js 20+** (with npm). No database server needed — local runs use a SQLite file.

```bash
./scripts/setup_local.sh      # venv, dependencies, backend/.env with a generated SECRET_KEY, npm install
./scripts/run_backend.sh      # terminal 1 → http://127.0.0.1:8000  (API docs: /api/docs)
./scripts/run_frontend.sh     # terminal 2 → http://localhost:5173
```

Open <http://localhost:5173>. The Vite dev server proxies `/api` to the back end, so cookies are same-origin.

### Sample users (local only)

Created automatically when `ENVIRONMENT=local` and `SEED_SAMPLE_DATA=true` (the defaults in `.env.example`).
They are **never** created in production. Their passwords are not in the code: they come from the
`SEED_*_PASSWORD` settings in `backend/.env` (`setup_local.sh` fills them with random values). If you create
`.env` by hand, set all five before the first start, otherwise the API stops with a message naming the missing one.

| Role | Email | Password setting |
|------|-------|------------------|
| Admin | `admin@schoolalumni.edu.in` | `SEED_ADMIN_PASSWORD` |
| MEO (Dr. B. R. Ambedkar Konaseema) | `meo@district.edu.in` | `SEED_MEO_PASSWORD` |
| Headmaster (S G G Z P High School) | `headmaster@ghshyd.edu.in` | `SEED_HEADMASTER_PASSWORD` |
| Student | `student1@alumni.edu.in`, `student2@alumni.edu.in` | `SEED_STUDENT_PASSWORD` |
| Alumni | `alumni1@alumni.edu.in` (contact visible), `alumni2@alumni.edu.in` (contact private) | `SEED_ALUMNI_PASSWORD` |
| Student awaiting approval | `pending.student@alumni.edu.in` | `SEED_STUDENT_PASSWORD` |

Passwords are applied when a user is first created. Changing a setting later does not change existing users;
delete `backend/data/` to reseed.

Test school created with the samples: **S G G Z P High School**, Mamidikuduru, Mamidikuduru mandal,
Dr. B. R. Ambedkar Konaseema district, Andhra Pradesh, India (staff, facilities, news, an event and a donor included).

To start over with a clean database, stop the back end and delete `backend/data/`.

### Google (Gmail) sign-in — optional locally

1. Google Cloud Console → *APIs & Services* → *Credentials* → *Create credentials* → **OAuth client ID** → *Web application*.
2. *Authorized JavaScript origins*: `http://localhost:5173` (add your production URL later). Use `localhost`, not `127.0.0.1`.
3. Put the client ID into `backend/.env`: `GOOGLE_CLIENT_ID=<id>.apps.googleusercontent.com` and restart the back end.

The browser obtains a Google ID token; the API verifies signature, audience, expiry and `email_verified`, then
signs in the matching account (linked by e-mail) or lets a new person choose a school and enter the approval workflow.
Without a client ID the button is replaced by a notice and e-mail/password login still works.

### Image uploads

Upload buttons appear wherever images apply (profile photo, school logo/banner, staff photo, facility photos, news
image, event banner, donor photo). Images are validated as real JPEG/PNG/GIF/WEBP files (max 5 MB), renamed to random
names and always served through `/api/media/<folder>/<id>.<ext>`:

* `STORAGE_BACKEND=local` (default) → `backend/data/uploads/`
* `STORAGE_BACKEND=s3` → private S3 bucket; the API redirects to a 5-minute presigned URL
* `STORAGE_BACKEND=both` → written to disk **and** S3 (disk preferred when serving)

To try S3 locally set `STORAGE_BACKEND=both`, `S3_BUCKET`, `S3_REGION` in `backend/.env` and provide AWS credentials
through the normal AWS chain (`aws configure` / `AWS_PROFILE`).

### E-mail

Approval, rejection, event-registration and password-reset e-mails are sent through SMTP when `SMTP_HOST` is set
(Amazon SES SMTP works). Without SMTP, mails are skipped and, in local mode only, the password-reset link is printed
in the back-end log.

## Tests

```bash
cd backend && .venv/bin/python -m pytest -q tests      # 24 tests: workflow, permissions, needs/donors, mentor offerings, uploads, S3, Google, privacy …
cd frontend && npm run build                              # production build check
```

## Project layout

```
backend/app/        main.py, config.py, models.py, schemas.py, security.py, storage.py, seed.py,
                    create_admin.py, routers/ (auth, locations, schools, content, events, alumni,
                    registrations, headmasters, needs, offerings, admin, media)
backend/tests/      API tests
backend/Dockerfile  FastAPI container image (python:3.11-slim, non-root)
frontend/Dockerfile React production build + nginx reverse proxy for Lightsail
docker-compose.yml  Lightsail production stack (backend + web + certbot)
frontend/src/       pages/, components/ (ResourceManager, ImageUpload, LocationSelect, SchoolPicker …)
scripts/            setup_local.sh, run_backend.sh, run_frontend.sh, setup_lightsail.sh, deploy.sh, init_ssl.sh, create_admin.sh
docs/               USER_GUIDE.md, DEPLOY_AWS.md
```

## Configuration reference (`backend/.env`)

See [`backend/.env.example`](backend/.env.example) — every variable is documented there.

## Notes and limitations

* Locations: all 26 districts of Andhra Pradesh are included with a **starter list of mandals** (21 mandals for
  Dr. B. R. Ambedkar Konaseema, 7–10 well-known mandals for each other district). Admins can add every remaining
  mandal in **Admin → Locations** without code changes.
* Tables are created automatically on start-up. For long-lived production databases introduce Alembic migrations
  before changing the schema.
* Known advisory: Pillow `GHSA-rr9w-vmjp-9cg9` (ImageMath) currently has no fixed release; the portal never uses
  `ImageMath` and only opens JPEG/PNG/GIF/WEBP, so it is not reachable. Re-run `pip-audit -r backend/requirements.txt`
  regularly and upgrade when a fix ships.
