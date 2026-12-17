# AD Graphics & Company — Deployment, Environment & QA Guide

## 1. Architecture Overview
- **Frontend & Public Platform (`apps/web`)**: Next.js 16.5.1 (App Router, Turbopack, Cache Components) serving:
  - Public acquisition flagship (`/` and all public SEO/AEO/GEO/LLMO routes)
  - Crawler & AI discovery endpoints (`/robots.txt`, `/sitemap.xml`, `/llms.txt`)
  - BFF Proxy API routes (`/api/enquiries` and `/api/os/[...path]`)
  - Internal ADX OS workspace (`/os/*`, marked `noindex, nofollow` and excluded from sitemaps)
- **Backend (`services/api`)**: FastAPI + SQLAlchemy Async + PostgreSQL 16 + Alembic (`001`–`005`) serving `/api/v1/health`, `/api/v1/auth/*`, `/api/v1/admin/*`, `/api/v1/public/*`, `/api/v1/crm/*`, `/api/v1/cms/*`.

---

## 2. Environment Variables

### 2.1 Root PostgreSQL (`/.env`, see `/.env.example`)
- `POSTGRES_DB`
- `POSTGRES_USER`
- `POSTGRES_PASSWORD`

### 2.2 Backend API (`/services/api/.env`, see `/services/api/.env.example`)
- `ENVIRONMENT` (`development` | `staging` | `production`)
- `DATABASE_URL` (`postgresql+asyncpg://...`)
- `JWT_SECRET_KEY` (>= 32 chars in staging/production)
- `REFRESH_TOKEN_HMAC_SECRET` (>= 32 chars in staging/production)
- `CORS_ORIGINS` (explicit HTTPS origins in production)
- `COOKIE_SECURE=true`, `COOKIE_SAMESITE="lax"` (or `"none"` over HTTPS)
- `PUBLIC_ENQUIRY_ORG_CODE="ADG"`
- `ENQUIRY_RATE_LIMIT_MAX_ATTEMPTS=6`, `ENQUIRY_RATE_LIMIT_WINDOW_SECONDS=300`
- `ENQUIRY_UPLOAD_DIR="storage/enquiries"`, `ENQUIRY_MAX_ATTACHMENT_BYTES=5242880`
- Optional SMTP email dispatch: `SMTP_HOST`, `SMTP_PORT`, `SMTP_USERNAME`, `SMTP_PASSWORD`, `SMTP_USE_TLS`, `ENQUIRY_NOTIFICATION_FROM`, `ENQUIRY_NOTIFICATION_TO`

### 2.3 Frontend Web (`/apps/web/.env.local`, see `/apps/web/.env.example`)
- `NEXT_PUBLIC_SITE_URL=https://www.adgraphicscompany.com`
- `API_BASE_URL=http://127.0.0.1:8000/api/v1` (or internal service URL behind reverse proxy)
- `NEXT_PUBLIC_CONTACT_EMAIL=` *(optional; set only when officially provisioned)*
- `NEXT_PUBLIC_GBP_URL=` *(optional; set once Google Business Profile link is verified)*
- `NEXT_PUBLIC_GA_MEASUREMENT_ID=` *(optional; GA4 Measurement ID `G-...`)*

---

## 3. Production Build & Startup Commands

### 3.1 Database & Backend Migration
1. Start PostgreSQL and ensure `services/api/.env` points to the migration owner DB URL.
2. Run Alembic migrations:
   ```bash
   cd services/api
   alembic upgrade head
   ```
3. Seed ADG baseline organisation, departments, roles, and permissions:
   ```bash
   python -m app.db.seed.foundation
   ```
4. Apply least-privilege runtime role grants (`infrastructure/docker/postgres-init-roles.sql`), including grants on `enquiries`, `cms_projects`, `cms_insights`, and `cms_service_overrides`.
5. Start FastAPI ASGI server:
   ```bash
   uvicorn app.main:app --host 0.0.0.0 --port 8000
   ```

### 3.2 Frontend Production Build
```bash
cd apps/web
npm ci
npm run lint
npm run build
npm run start
```

---

## 4. Legacy URL Redirects Configured (`apps/web/next.config.ts`)
- Legacy internal ADX OS paths (`/crm`, `/commercial`, `/procurement`, `/workforce`, `/finance`, `/tenders`, `/documents`, `/ai-automations`, `/administration`, `/settings`) redirect cleanly to `/os/<segment>`.
- `/` and `/projects` serve the public website (`https://www.adgraphicscompany.com/` and `/projects`).
- `/about`, `/services`, `/gallery`, `/contact` preserve existing public URL paths directly.
