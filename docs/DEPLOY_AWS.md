# Deploying the Student Alumni Portal on AWS

This guide deploys the portal with managed AWS services: static React site on **S3 + CloudFront**, FastAPI container on
**ECS Fargate** behind an **Application Load Balancer**, **RDS PostgreSQL** for data and a private **S3 bucket** for
uploaded images. Region used in examples: `ap-south-1` (Mumbai). Replace `example.org`, account IDs and names.

> The commands below could not be executed from the development machine (no AWS account, no container runtime).
> Review each step in a non-production account first.

## 1. Architecture

```mermaid
flowchart LR
  U[Browser] -->|HTTPS portal.example.org| CF[CloudFront]
  CF -->|"/* (React app)"| S3F[(S3 frontend bucket<br/>private, OAC)]
  CF -->|"/api/* HTTPS + secret header"| ALB[Application Load Balancer]
  ALB --> ECS[ECS Fargate service<br/>FastAPI container]
  ECS --> RDS[(RDS PostgreSQL)]
  ECS -->|put / presign| S3U[(S3 uploads bucket<br/>private)]
  ECS --> SM[Secrets Manager]
  ECS --> SES[SES SMTP]
  ECS --> CW[CloudWatch Logs]
  U -.Google sign-in.-> G[Google Identity]
```

Everything is served from one domain, so the HttpOnly session cookie is same-origin (no CORS needed).
Images are requested as `/api/media/...`; the API answers with a 5-minute presigned S3 URL, so the bucket stays private.

## 2. AWS services required

| Service | Purpose |
|---------|---------|
| **VPC** (2 AZs, public + private subnets, NAT gateway or VPC endpoints) | Network isolation |
| **Security groups** | ALB ← CloudFront only; ECS ← ALB only; RDS ← ECS only |
| **S3** – frontend bucket | Static React build (private, CloudFront Origin Access Control) |
| **S3** – uploads bucket | Uploaded images (private, SSE-S3 encryption, Block Public Access) |
| **CloudFront** | HTTPS entry point, routes `/api/*` to ALB and everything else to S3 |
| **ACM** | TLS certificates: one in **us-east-1** (CloudFront) and one in the app region (ALB) |
| **Route 53** (or any DNS) | `portal.example.org` → CloudFront, `origin.example.org` → ALB |
| **Application Load Balancer** | HTTPS 443 → ECS tasks, health check `/api/health` |
| **ECR** | Backend container image |
| **ECS on Fargate** | Runs the FastAPI container (non-root, read-only root filesystem) |
| **RDS for PostgreSQL** (Multi-AZ for production) | Application database, encrypted, automated backups |
| **Secrets Manager** | `SECRET_KEY`, `DATABASE_URL`, SMTP credentials, Google client ID, origin-verify header |
| **IAM** | Task execution role, task role (S3 access), deploy user/role |
| **CloudWatch Logs & Alarms** | Container logs (JSON), 5xx / CPU / RDS alarms |
| **SES** (optional) | SMTP for approval, event and password-reset e-mails |
| **AWS WAF** (recommended) | Managed rule sets and rate limiting on CloudFront |
| **Systems Manager (SSM)** | ECS Exec to create the first administrator |

External: a **registered domain**, and a **Google Cloud project** with an OAuth 2.0 *Web application* client ID.

## 3. Software dependencies

Build machine: AWS CLI v2 (+ Session Manager plugin), Docker or Podman (run `podman login registry.redhat.io` — the
base image is `registry.redhat.io/ubi9/ubi-minimal`), Node.js 20+, Python 3.11+ (only for local tests).

Back end (`backend/requirements.txt`): fastapi 0.170.3, uvicorn 0.58.0, SQLAlchemy 2.1.10, pydantic 2.14.4,
pydantic-settings 2.16.4, PyJWT 2.15.1, bcrypt 5.1.0, boto3 1.45.9, python-multipart 0.0.37, google-auth 2.63.7,
requests 2.34.2, Pillow 13.0.0, psycopg 3.3.11. Dev only (`requirements-dev.txt`): pytest, httpx2.

Front end (`frontend/package.json`): react 19.3.1, react-dom 19.3.1, react-router-dom 7.18.8, @react-oauth/google 0.13.5;
dev: vite 8.4.6, @vitejs/plugin-react 6.4.0. Run `pip-audit -r backend/requirements.txt` and `npm audit` in CI and before each release.

## 4. Deployment steps

Set shell variables once:

```bash
export AWS_REGION=ap-south-1
export ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
export DOMAIN=portal.example.org          # public site
export ORIGIN_DOMAIN=origin.example.org   # ALB (never shared with users)
export UPLOADS_BUCKET=schoolportal-uploads-$ACCOUNT_ID
export FRONTEND_BUCKET=schoolportal-web-$ACCOUNT_ID
```

### 4.1 Network

Console → VPC → *Create VPC* → **VPC and more**: 2 AZs, 2 public subnets, 2 private subnets, 1 NAT gateway (or add
VPC endpoints for ECR, S3, Secrets Manager, CloudWatch Logs). Create three security groups in this VPC:

* `sg-alb`: inbound 443 from the CloudFront managed prefix list (`com.amazonaws.global.cloudfront.origin-facing`).
* `sg-ecs`: inbound 8000 from `sg-alb`.
* `sg-rds`: inbound 5432 from `sg-ecs`.

### 4.2 S3 buckets

```bash
for B in $UPLOADS_BUCKET $FRONTEND_BUCKET; do
  aws s3api create-bucket --bucket $B --region $AWS_REGION \
    --create-bucket-configuration LocationConstraint=$AWS_REGION
  aws s3api put-public-access-block --bucket $B --public-access-block-configuration \
    BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true
  aws s3api put-bucket-encryption --bucket $B --server-side-encryption-configuration \
    '{"Rules":[{"ApplyServerSideEncryptionByDefault":{"SSEAlgorithm":"AES256"}}]}'
done
aws s3api put-bucket-versioning --bucket $UPLOADS_BUCKET --versioning-configuration Status=Enabled
```

### 4.3 RDS PostgreSQL

```bash
aws rds create-db-subnet-group --db-subnet-group-name schoolportal \
  --db-subnet-group-description schoolportal --subnet-ids subnet-PRIV1 subnet-PRIV2
aws rds create-db-instance --db-instance-identifier schoolportal --engine postgres \
  --db-instance-class db.t4g.small --allocated-storage 20 --storage-encrypted \
  --master-username portaladmin --manage-master-user-password \
  --db-name schoolportal --db-subnet-group-name schoolportal \
  --vpc-security-group-ids sg-RDS --no-publicly-accessible \
  --backup-retention-period 7 --multi-az --deletion-protection
```

`--manage-master-user-password` lets RDS keep the password in Secrets Manager. Fetch it to build the URL in 4.4:
`aws secretsmanager get-secret-value --secret-id <rds-secret-arn> --query SecretString --output text`.

### 4.4 Secrets

```bash
SECRET_KEY=$(python3 -c "import secrets; print(secrets.token_urlsafe(64))")
ORIGIN_TOKEN=$(python3 -c "import secrets; print(secrets.token_urlsafe(32))")
aws secretsmanager create-secret --name schoolportal/secret-key    --secret-string "$SECRET_KEY"
aws secretsmanager create-secret --name schoolportal/origin-token  --secret-string "$ORIGIN_TOKEN"
# URL-encode special characters in the password
aws secretsmanager create-secret --name schoolportal/database-url \
  --secret-string "postgresql+psycopg://portaladmin:<PASSWORD>@<RDS-ENDPOINT>:5432/schoolportal?sslmode=require"
aws secretsmanager create-secret --name schoolportal/google-client-id --secret-string "<id>.apps.googleusercontent.com"
# optional SMTP (SES SMTP credentials): schoolportal/smtp-user, schoolportal/smtp-password
```

### 4.5 Build and push the image

```bash
aws ecr create-repository --repository-name schoolportal-api --image-scanning-configuration scanOnPush=true
aws ecr get-login-password | docker login --username AWS --password-stdin $ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com
cd backend
docker build -t schoolportal-api .
docker tag schoolportal-api $ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com/schoolportal-api:1.0.0
docker push $ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com/schoolportal-api:1.0.0
```

The container binds to its own private IP (see `backend/entrypoint.py`), not `0.0.0.0`.
Build on an `arm64` host (or use `--platform linux/amd64`) to match the Fargate CPU architecture you choose.

### 4.6 IAM roles

* **Execution role** `schoolportalExecutionRole`: managed policy `AmazonECSTaskExecutionRolePolicy` plus
  `secretsmanager:GetSecretValue` on the `schoolportal/*` secrets.
* **Task role** `schoolportalTaskRole` (trust: `ecs-tasks.amazonaws.com`):

```json
{
  "Version": "2012-10-17",
  "Statement": [
    { "Effect": "Allow", "Action": ["s3:PutObject", "s3:GetObject"],
      "Resource": "arn:aws:s3:::UPLOADS_BUCKET/uploads/*" },
    { "Effect": "Allow", "Action": ["ssmmessages:CreateControlChannel", "ssmmessages:CreateDataChannel",
      "ssmmessages:OpenControlChannel", "ssmmessages:OpenDataChannel"], "Resource": "*" }
  ]
}
```

No AWS access keys are used anywhere; boto3 picks up the task role automatically.

### 4.7 Load balancer

1. ACM (**ap-south-1**): request a certificate for `$ORIGIN_DOMAIN`, validate via DNS.
2. EC2 → *Create target group*: type **IP**, HTTP, port **8000**, health check path `/api/health`.
3. *Create ALB* (internet-facing, public subnets, `sg-alb`), HTTPS :443 listener with the ACM certificate and
   security policy `ELBSecurityPolicy-TLS13-1-2-2021-06`.
4. Listener rules: **default action → fixed response 403**; add rule *if HTTP header `X-Origin-Verify` equals
   `$ORIGIN_TOKEN` → forward to the target group*. Direct hits on the ALB are therefore rejected.
5. Route 53: `$ORIGIN_DOMAIN` alias → ALB.

### 4.8 ECS service

```bash
aws logs create-log-group --log-group-name /ecs/schoolportal-api
aws logs put-retention-policy --log-group-name /ecs/schoolportal-api --retention-in-days 90
aws ecs create-cluster --cluster-name schoolportal
```

`taskdef.json` (replace placeholders, then `aws ecs register-task-definition --cli-input-json file://taskdef.json`):

```json
{
  "family": "schoolportal-api",
  "networkMode": "awsvpc",
  "requiresCompatibilities": ["FARGATE"],
  "cpu": "512", "memory": "1024",
  "executionRoleArn": "arn:aws:iam::ACCOUNT:role/schoolportalExecutionRole",
  "taskRoleArn": "arn:aws:iam::ACCOUNT:role/schoolportalTaskRole",
  "volumes": [{ "name": "tmp" }],
  "containerDefinitions": [{
    "name": "api",
    "image": "ACCOUNT.dkr.ecr.ap-south-1.amazonaws.com/schoolportal-api:1.0.0",
    "essential": true,
    "readonlyRootFilesystem": true,
    "user": "1001",
    "portMappings": [{ "containerPort": 8000 }],
    "linuxParameters": { "initProcessEnabled": true, "capabilities": { "drop": ["ALL"] } },
    "mountPoints": [{ "sourceVolume": "tmp", "containerPath": "/tmp" }],
    "environment": [
      { "name": "ENVIRONMENT", "value": "production" },
      { "name": "SEED_SAMPLE_DATA", "value": "false" },
      { "name": "STORAGE_BACKEND", "value": "s3" },
      { "name": "S3_BUCKET", "value": "UPLOADS_BUCKET" },
      { "name": "S3_REGION", "value": "ap-south-1" },
      { "name": "FRONTEND_URL", "value": "https://portal.example.org" },
      { "name": "CORS_ORIGINS", "value": "https://portal.example.org" }
    ],
    "secrets": [
      { "name": "SECRET_KEY",       "valueFrom": "arn:aws:secretsmanager:ap-south-1:ACCOUNT:secret:schoolportal/secret-key" },
      { "name": "DATABASE_URL",     "valueFrom": "arn:aws:secretsmanager:ap-south-1:ACCOUNT:secret:schoolportal/database-url" },
      { "name": "GOOGLE_CLIENT_ID", "valueFrom": "arn:aws:secretsmanager:ap-south-1:ACCOUNT:secret:schoolportal/google-client-id" }
    ],
    "logConfiguration": { "logDriver": "awslogs", "options": {
      "awslogs-group": "/ecs/schoolportal-api", "awslogs-region": "ap-south-1", "awslogs-stream-prefix": "api" } }
  }]
}
```

Add `SMTP_HOST` (e.g. `email-smtp.ap-south-1.amazonaws.com`) to `environment` and `SMTP_USER`/`SMTP_PASSWORD`
(+ `SMTP_FROM` a verified SES identity) to `secrets` to enable e-mail.

```bash
aws ecs create-service --cluster schoolportal --service-name api --task-definition schoolportal-api \
  --desired-count 2 --launch-type FARGATE --enable-execute-command \
  --network-configuration "awsvpcConfiguration={subnets=[subnet-PRIV1,subnet-PRIV2],securityGroups=[sg-ECS],assignPublicIp=DISABLED}" \
  --load-balancers "targetGroupArn=TG_ARN,containerName=api,containerPort=8000" \
  --health-check-grace-period-seconds 60
```

On first start the API creates the tables and the Andhra Pradesh districts/mandals.

### 4.9 Create the first administrator

Sample users are **not** created in production. Use ECS Exec (needs the Session Manager plugin for the AWS CLI):

```bash
TASK=$(aws ecs list-tasks --cluster schoolportal --service-name api --query 'taskArns[0]' --output text)
aws ecs execute-command --cluster schoolportal --task $TASK --container api --interactive \
  --command "python3.11 -m app.create_admin --email admin@example.org --first-name Admin"
```

You are prompted for the password (8+ characters, letters and digits). Then create MEOs, headmasters and schools from
the Admin screens.

### 4.10 Front end: S3 + CloudFront

1. ACM in **us-east-1**: certificate for `$DOMAIN`.
2. Build and upload:

```bash
cd frontend && npm ci && npm run build
aws s3 sync dist s3://$FRONTEND_BUCKET --delete
```

3. CloudFront → *Create distribution*:
   * Origin 1: `$FRONTEND_BUCKET` S3 REST endpoint with a new **Origin Access Control**; copy the bucket policy that
     CloudFront proposes (allows `cloudfront.amazonaws.com` with `AWS:SourceArn` = this distribution).
   * Origin 2: `$ORIGIN_DOMAIN`, protocol **HTTPS only**, TLS 1.2+, custom header `X-Origin-Verify: <ORIGIN_TOKEN>`.
   * Behavior `/api/*` → origin 2; allowed methods **all**; cache policy **CachingDisabled**
     (`4135ea2d-6df8-44a3-9df3-4b5a84be39ad`); origin request policy **AllViewerExceptHostHeader**
     (`b689b0a8-53d0-40ab-baf2-68738e2966ac`) so cookies reach the API; viewer protocol *Redirect HTTP to HTTPS*.
   * Default behavior `*` → origin 1; cache policy **CachingOptimized**; attach this **CloudFront Function**
     (viewer request) so React Router deep links work (do *not* use custom error pages — they would also rewrite API errors):

```js
function handler(event) {
  var request = event.request;
  if (request.uri.indexOf('.') === -1) { request.uri = '/index.html'; }
  return request;
}
```

   * Alternate domain name `$DOMAIN`, certificate from step 1, minimum TLS **TLSv1.2_2021**, default root object `index.html`.
   * Attach an **AWS WAF** web ACL (AWS managed common rules + rate-based rule).
4. Route 53: `$DOMAIN` alias → the CloudFront distribution.

### 4.11 Google sign-in

Google Cloud Console → Credentials → your OAuth client → *Authorized JavaScript origins*: add `https://portal.example.org`.
(Keep `http://localhost:5173` for local work.) The client ID is the secret `schoolportal/google-client-id`.

### 4.12 Verify

1. `https://portal.example.org` loads; `https://portal.example.org/api/health` returns `{"status":"ok"}`;
   `https://origin.example.org/api/health` returns 403.
2. Log in as the administrator, create a school (District/Mandal drop-downs list Andhra Pradesh only), upload a logo and check it is
   shown and exists under `s3://$UPLOADS_BUCKET/uploads/schools/`.
3. Register a student, approve as headmaster and MEO, log in as the student.
4. Try *Continue with Google*.

## 5. Operations

* **Releases** — build/push a new image tag, register a new task definition revision, `aws ecs update-service
  --force-new-deployment` (rolling, zero downtime with 2+ tasks). Front end: `s3 sync` then
  `aws cloudfront create-invalidation --distribution-id ID --paths "/index.html"`.
* **Scaling** — ECS service auto scaling on CPU 60 %; RDS storage autoscaling.
* **Logs** — CloudWatch `/ecs/schoolportal-api` (JSON). Failed logins are logged as `Failed login`; create a metric
  filter + alarm for bursts. Retain security logs ≥ 90 days.
* **Backups** — RDS automated backups (7 days+) and S3 versioning on the uploads bucket.
* **Schema changes** — tables are created automatically; adopt Alembic migrations before altering existing tables.
* **Security checklist** — secrets only in Secrets Manager; rotate `SECRET_KEY` (invalidates sessions) and the
  origin-verify token periodically; ECR scan-on-push; patch the image monthly; keep `ENVIRONMENT=production`
  (secure cookies, HSTS, API docs disabled, no sample users); restrict who can use ECS Exec.
* **Cost drivers** — NAT gateway, RDS Multi-AZ, ALB, Fargate tasks. For a pilot use one task, single-AZ RDS
  `db.t4g.micro` and VPC endpoints instead of NAT.

## 6. Tear down

Delete the CloudFront distribution, ECS service/cluster, ALB + target group, RDS instance (remove deletion protection),
empty and delete both S3 buckets, ECR repository, secrets, IAM roles, log group and VPC.
