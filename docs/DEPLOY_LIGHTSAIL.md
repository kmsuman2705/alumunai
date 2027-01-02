# Deploying on AWS Lightsail with Docker Compose

This is the simplest single-server deployment: one Lightsail VM runs **Nginx (React SPA + HTTPS)** and **FastAPI**,
with SQLite and uploaded images stored on a persistent Docker volume. No RDS, S3, ECS or ECR required.

* Public ports: **80** and **443** only (FastAPI is never exposed directly).
* Everything is on one origin, so the HttpOnly session cookie works without CORS configuration.
* `docker compose build`, `docker compose up -d`, `docker compose down` are the only commands needed.

## 1. Create the Lightsail instance

1. AWS Lightsail → **Create instance** → Linux/Unix → **Ubuntu 24.04 LTS** (or 22.04).
2. Size: **$10/month (2 GB RAM)** or larger for production traffic.
3. Attach a **static IP** and open ports **80** and **443** in the instance's firewall (Networking tab).
4. Point your domain's DNS **A record** to the static IP (e.g. `portal.example.org`).
5. SSH in (`ssh ubuntu@<static-ip>`) and install Docker:

```bash
sudo apt-get update
sudo apt-get install -y ca-certificates curl
sudo install -m 0755 -d /etc/apt/keyrings
sudo curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
sudo chmod a+r /etc/apt/keyrings/docker.asc
echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] \
  https://download.docker.com/linux/ubuntu $(. /etc/os-release && echo $VERSION_CODENAME) stable" \
  | sudo tee /etc/apt/sources.list.d/docker.list > /dev/null
sudo apt-get update
sudo apt-get install -y docker-ce docker-ce-cli containerd.io docker-compose-plugin
sudo usermod -aG docker $USER
newgrp docker
```

6. Clone/copy this repository to the server, e.g. `/home/ubuntu/ruralschoolsalumniportal`, and `cd` into it.

## 2a. One-shot setup with a domain (recommended)

`scripts/setup_lightsail.sh` generates `.env` (with a random `SECRET_KEY` and `ADMIN_PASSWORD`), points the
domain's DNS A record at this server, builds/starts the stack, issues the HTTPS certificate and creates the
first admin:

```bash
./scripts/setup_lightsail.sh schoolalumuni.suwebsolutions.com
```

With no argument it defaults to `schoolalumuni.suwebsolutions.com`. If your DNS is hosted in Route 53 and the
AWS CLI is installed, pass `ROUTE53_ZONE_ID=Z...` to create/update the A record automatically; otherwise the
script prints the A record to add at your DNS provider and waits for you to confirm. It prints the final URL
and admin credentials when done.

## 2. Configure `.env` (manual alternative)

```bash
cp .env.deploy.example .env
python3 -c "import secrets; print(secrets.token_urlsafe(64))"   # paste into SECRET_KEY
nano .env
```

Set at least:

| Variable | Value |
|----------|-------|
| `DOMAIN` | Your domain, e.g. `portal.example.org` (used by nginx `server_name` and certbot) |
| `SECRET_KEY` | A random string of >= 32 characters |
| `FRONTEND_URL` | `https://portal.example.org` (used in password-reset links) |
| `CORS_ORIGINS` | `https://portal.example.org` |
| `ADMIN_EMAIL` | Email for Let's Encrypt certificate registration |
| `ADMIN_PASSWORD` | Password for the first admin (8+ chars, letters and digits) |
| `SSL_ENABLED` | `false` initially, changed to `true` by `scripts/init_ssl.sh` |

`ENVIRONMENT=production` keeps cookies secure and disables API docs. By default
`SEED_SAMPLE_DATA=true` + `ALLOW_DEMO_DATA=true` seed a demo school, sample users and the bundled images/banners
so the portal is populated immediately after `docker compose build && docker compose up -d` (generated
`SEED_*_PASSWORD` values are written to `.env`). For a clean real-only production site, set both to `false`
and remove the `backend_data` volume before starting.

## 3. Build and start

```bash
./scripts/deploy.sh up
# equivalent to: docker compose build && docker compose up -d
```

This builds both images (`backend` and `web`), starts them, and creates the `backend_data` volume.
Check `docker compose ps` / `./scripts/deploy.sh logs`.

At this point the app is reachable over **HTTP** on `http://<domain>`.

## 4. Enable HTTPS (Let's Encrypt)

```bash
./scripts/init_ssl.sh
```

This runs certbot with the webroot challenge, writes certificates to `./certbot/conf`, sets `SSL_ENABLED=true`
in `.env`, and recreates the `web` container. The `certbot` service renews certificates automatically, and nginx
reloads when they change.

Before running this, make sure DNS for `DOMAIN` resolves to the Lightsail static IP and ports 80/443 are open.

## 5. Administrator (created automatically)

`ADMIN_EMAIL` and `ADMIN_PASSWORD` from `.env` are passed to the backend, which creates the first
administrator automatically on startup (idempotent — existing admins are never overwritten, so a password
changed in the UI is preserved). So `docker compose build && docker compose up -d` gives you a working
login immediately at `https://<domain>` with `admin@<domain>` / `ADMIN_PASSWORD`.

To reset/create an admin manually at any time:

```bash
./scripts/create_admin.sh admin@yourdomain.org
```

It reads `ADMIN_PASSWORD` from `.env` (or prompts if blank), creates the admin account and seeds Andhra Pradesh
districts/mandals. Sign in at `https://<domain>/login` and create MEOs, headmasters and schools from the Admin screens.

If you enabled Google sign-in, add `GOOGLE_CLIENT_ID` to `.env`, run `./scripts/deploy.sh up` to recreate the
backend, and add `https://<domain>` to *Authorized JavaScript origins* in Google Cloud Console.

## 6. Daily commands

```bash
./scripts/deploy.sh up        # build + start / update (after code or .env changes)
./scripts/deploy.sh build     # rebuild images only
./scripts/deploy.sh down      # stop and remove containers (data volumes are kept)
./scripts/deploy.sh restart   # restart containers
./scripts/deploy.sh logs      # follow logs
./scripts/deploy.sh status    # container status
```

Plain Docker Compose equivalents: `docker compose build`, `docker compose up -d`, `docker compose down`.

## 7. Backups and upgrades

* **Database + local uploads** live in the `backend_data` Docker volume. Back up with:

  ```bash
  docker compose exec -T backend tar -C /app/data -czf - . > backup-$(date +%F).tar.gz
  ```

  Restore by stopping the stack and extracting the archive back into the volume.

* **Code updates**: pull/copy the new code, then `./scripts/deploy.sh up`. SQLite schema changes are applied
  automatically on startup (`create_all` + `_add_missing_columns`).
* **Optional S3 uploads**: set `STORAGE_BACKEND=s3` (or `both`), `S3_BUCKET` and `S3_REGION` in `.env`, and
  provide credentials via an attached Lightsail IAM role or `~/.aws/credentials` mounted into the backend.
  For RDS PostgreSQL, change `DATABASE_URL` in `docker-compose.yml` (the compose file currently pins SQLite to
  `/app/data/schoolportal.db`).
