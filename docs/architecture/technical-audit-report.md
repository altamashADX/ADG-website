# ADX OS & AD Graphics & Company — Phase 1 Technical Audit Report

**Audit Date:** 2026-12-16  
**Repository:** `adx-os`  
**Target Domain:** `https://www.adgraphicscompany.com/`  
**Organisation:** AD Graphics & Company (ADG), Kolkata, West Bengal, India

---

## 1. Existing Repository Inventory

### 1.1 Monorepo Structure
- `apps/web` — Next.js `16.5.1` (App Router, Turbopack, `cacheComponents: true`, `partialPrefetching: true`), React `19.3.1`, TypeScript `5`, Tailwind CSS `4.3.3`, `lucide-react`.
- `services/api` — FastAPI `0.4.0` ASGI service, SQLAlchemy Async, `asyncpg`, PostgreSQL 16, Alembic (`001`–`004`), Pydantic v2, Argon2id (`pwdlib`), PyJWT, rate limiting, structured JSON logging with `X-Request-ID` correlation.
- `infrastructure/docker` & `infrastructure/backup` — Docker Compose PostgreSQL 16 service, least-privilege `adx_os_app` runtime role SQL, encrypted backup (`backup_postgres.py`) and restore (`restore_postgres.py`) tooling.
- `docs/database` — Role provisioning, runtime transition, and restore verification runbooks.

### 1.2 Existing Frontend Routes (`apps/web/app`)
Currently, `apps/web` contains only the internal ADX OS workspace routes under `app/(workspace)`:
- `/` — Command Centre (`CommandCentreView`)
- `/crm` — CRM & Clients (`CrmWorkspace`)
- `/commercial` — Commercial (`CommercialWorkspace`)
- `/projects` — Projects (`ProjectsWorkspace`)
- `/procurement` — Procurement (`ProcurementWorkspace`)
- `/workforce` — Workforce (`WorkforceWorkspace`)
- `/finance` — Finance (`FinanceWorkspace`)
- `/tenders` — Government Tenders (`TendersWorkspace`)
- `/documents` — Documents (`DocumentsWorkspace`)
- `/ai-automations` — AI & Automations (`AiAutomationsWorkspace`)
- `/administration` — Administration (`AdministrationWorkspace`)
- `/settings` — Settings (`SettingsView`)

**Audit Findings on Frontend:**
- All 12 workspace views currently render static demo records from `apps/web/lib/demo-data.ts`.
- There are **zero public-facing marketing/service/portfolio/enquiry pages** yet (`/about`, `/services`, `/gallery`, `/contact`, `/quote`, `/insights`, `/faqs`, `/privacy-policy`, `/terms-and-conditions`).
- There are **zero SEO/crawler routes** (`robots.txt`, `sitemap.xml`, `llms.txt`, JSON-LD structured data, canonical URLs, or GA4 attribution hooks).
- There is no Cloudflare Pages configuration (`wrangler.toml` / `functions/`) in the repository; the codebase is built on Next.js App Router + FastAPI + PostgreSQL. Retaining Next.js + FastAPI is the correct architectural decision.

### 1.3 Existing Backend Endpoints (`services/api/app/api`)
- `GET /api/v1/health` — Service health & version metadata.
- `POST /api/v1/auth/login`, `POST /api/v1/auth/refresh`, `POST /api/v1/auth/logout`, `POST /api/v1/auth/logout-all`, `GET /api/v1/auth/me`, `GET /api/v1/auth/sessions`, `POST /api/v1/auth/select-organisation`, `GET /api/v1/auth/permissions`.
- `GET /api/v1/admin/permissions`, `GET/POST/PATCH /api/v1/admin/roles`, `PUT /api/v1/admin/roles/{role_id}/permissions`, `GET/PATCH /api/v1/admin/memberships`, `POST/DELETE /api/v1/admin/memberships/{membership_id}/roles`, `GET /api/v1/admin/audit-logs`, `GET /api/v1/admin/audit-logs/{id}`.

**Audit Findings on Backend:**
- Database schema (`001`–`004`) defines `organisations` (seeded with `ADG` / `AD Graphics & Company`), `departments`, `users`, `organisation_memberships`, `roles`, `permissions` (41 permissions including `crm.enquiry.*`), `role_permissions`, `user_roles`, `user_sessions`, and append-only `audit_logs` protected by PostgreSQL trigger `trg_audit_logs_prevent_mutation`.
- No public enquiry ingestion table/endpoint, no persistent CRM enquiry API, and no CMS tables/APIs for portfolio projects, service overrides, or technical insights exist yet.
- Per `docs/database/runtime-role-transition.md`, any new tables added in Alembic migration `005` must receive explicit grants for `adx_os_app` in `infrastructure/docker/postgres-init-roles.sql`.

---

## 2. Route Conflict & Migration Plan (Architectural Necessity)

### Why a Route Namespace Migration is Required
The existing internal ADX OS Command Centre occupies `/` and internal project tracking occupies `/projects`. Those paths conflict directly with the public flagship website (`https://www.adgraphicscompany.com/` and `/projects/` Selected Projects).

### Affected Components
- `apps/web/app/(workspace)/*`
- `apps/web/lib/modules.ts`
- `apps/web/components/layout/Sidebar.tsx`
- `apps/web/components/shell/CommandBar.tsx`
- `apps/web/next.config.ts`

### Migration Plan & Compatibility Preservation
1. Move all 12 ADX OS internal workspace routes under `/os/*` (`/os`, `/os/crm`, `/os/commercial`, `/os/projects`, `/os/procurement`, `/os/workforce`, `/os/finance`, `/os/tenders`, `/os/documents`, `/os/ai-automations`, `/os/administration`, `/os/settings`) and add `/os/login` wired to `/api/v1/auth/login`.
2. Update `MODULE_REGISTRY` routes in `apps/web/lib/modules.ts` to `/os/...` and preserve every existing workspace view component and UI shell feature (`CommandBar`, `CommandPalette`, `InspectorDrawer`, `ThemeProvider`).
3. Configure permanent redirects in `apps/web/next.config.ts` for legacy internal workspace paths (`/crm` -> `/os/crm`, `/commercial` -> `/os/commercial`, `/procurement` -> `/os/procurement`, `/workforce` -> `/os/workforce`, `/finance` -> `/os/finance`, `/tenders` -> `/os/tenders`, `/documents` -> `/os/documents`, `/ai-automations` -> `/os/ai-automations`, `/administration` -> `/os/administration`, `/settings` -> `/os/settings`). `/` and `/projects` serve the public website.
4. Exclude `/os` and `/os/*` from `sitemap.xml`, disallow `/os/` in `robots.txt`, and emit `robots: { index: false, follow: false }` in `(workspace)/layout.tsx`.

---

## 3. Verified Business Facts & Integrity Constraints

Verified facts strictly from the project brief and ADG seed catalog:
- **Business Name:** AD Graphics & Company (ADG)
- **Office Address:** 47 Muzaffar Ahmed Street, Kolkata – 700016, West Bengal, India
- **Factory Address:** 8A, Ripon Street, Kolkata – 700016, West Bengal, India
- **Phone / WhatsApp:** `+91 98310 62459` (`tel:+919831062459`, `https://wa.me/919831062459`)
- **Website:** `https://www.adgraphicscompany.com/`
- **Three Pillars:** Spaces & Interiors; Signage & Branding; Fabrication & Engineering

**Non-Verified / Unconfirmed Items (Must NOT Be Fabricated):**
- Official contact email address (configurable via `NEXT_PUBLIC_CONTACT_EMAIL` / `ENQUIRY_NOTIFICATION_TO`; never hardcode an unverified address as confirmed)
- Real completed project photography, client names, or case study metrics (portfolio dossiers use architectural blueprint diagrams and are explicitly labeled as awaiting approved project photography until uploaded via ADX OS)
- Ratings, reviews, review counts, opening hours, exact latitude/longitude coordinates, certifications, awards, years in business, or social profile URLs (omitted from HTML and JSON-LD unless verified via environment/CMS configuration).

---

## 4. Preservation Checklist
- [x] Preserve `services/api/alembic/versions/001`–`004` untouched.
- [x] Preserve `services/api/app/api/routes/health.py`, `auth.py`, `admin.py` contracts.
- [x] Preserve `services/api/tests/*` fail-closed disposable DB guard and existing 82 tests.
- [x] Preserve existing uncommitted Phase 8.3 restore files in working tree untouched.
- [x] Preserve ADX OS workspace shell, theme switcher, command palette, and module registry under `/os`.
