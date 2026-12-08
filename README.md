# Krowdly

Krowdly is an MVP for discovering nearby businesses, viewing transparent crowd and waiting-time estimates, and helping business owners connect an on-premises CCTV worker that publishes anonymous occupancy metadata.

The application has two parts:

- `frontend/`: Next.js customer and business-owner dashboard.
- `backend/`: FastAPI API, SQLAlchemy models, rule-based predictions, and the optional local YOLO/ByteTrack worker.

## What is implemented

- Customer and business-owner registration, login, password reset OTP, and role checks.
- Business profile, service/price, opening-hours, and category-specific operations settings.
- Location permission or manual coordinates, exact radius filtering, OpenStreetMap/Leaflet map, category filters, and sorting.
- Owner-authenticated manual and AI-video occupancy updates, crowd-level calculations, historical occupancy chart, and public business detail pages.
- Transparent rule-based waiting-time and historical-pattern estimates for salons, restaurants, and other businesses. The API labels data quality and does not claim to use trained ML predictions.
- Owner-consented camera registration, local MP4/RTSP worker support, camera health reporting, and anonymous metadata-only reporting.
- After-hours alerts with weekly schedules, holiday exceptions, trusted staff/cleaning windows, grace periods, multi-frame confirmation, continuous-event deduplication, owner dashboard records, phone verification, and Twilio/demo notification status.

## Local setup

### Backend

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Generate a strong local/deployment secret when needed:
python3 -c 'import secrets; print(secrets.token_urlsafe(48))'
uvicorn app.main:app --reload --port 8000
```

The API is available at `http://127.0.0.1:8000` and the OpenAPI page is at `/docs`.

For the optional video worker:

```bash
pip install -r requirements-ai.txt
```

The worker keeps the video source local and sends only occupancy metadata. See [backend/AI_VIDEO.md](backend/AI_VIDEO.md).

### Frontend

```bash
cd frontend
npm ci
cp .env.example .env.local
npm run dev
```

Open `http://localhost:3000`.

Set `NEXT_PUBLIC_API_URL` to the backend origin when it is not running on `http://127.0.0.1:8000`.

## Environment variables

### Backend

| Variable | Required | Purpose |
| --- | --- | --- |
| `APP_ENV` | Yes in deployment | Set to `production` to enable fail-closed production checks, host validation, HSTS, and rate limiting. |
| `DATABASE_URL` | No | SQLAlchemy async URL. The existing local database default remains `sqlite+aiosqlite:///./crowdcheck.db` for compatibility; hosted PostgreSQL uses `postgresql+asyncpg://...`. |
| `SECRET_KEY` | Yes in deployment | Long random JWT signing secret. Replace the example value. |
| `ALGORITHM` | No | JWT algorithm; default `HS256`. |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | No | JWT lifetime. |
| `BACKEND_CORS_ORIGINS` | Yes in deployment | Comma-separated frontend origins, for example `https://krowdly.vercel.app`. |
| `ALLOWED_HOSTS` | Yes in deployment | Comma-separated backend hostnames, without `https://`; never use `*`. |
| `RATE_LIMIT_ENABLED` | No | Production defaults to `true`; local development defaults to `false`. |
| `RATE_LIMIT_WINDOW_SECONDS` | No | Fixed-window duration for the in-process abuse guardrail. |
| `RATE_LIMIT_AUTH_REQUESTS`, `RATE_LIMIT_DISCOVERY_REQUESTS`, `RATE_LIMIT_INGEST_REQUESTS` | No | Per-IP limits for login/registration/reset, nearby discovery, and occupancy/camera ingestion. |
| `PASSWORD_RESET_OTP_EXPIRE_MINUTES` | No | Password-reset OTP lifetime. |
| `PASSWORD_RESET_MAX_ATTEMPTS` | No | Maximum incorrect password-reset attempts. |
| `SMTP_HOST`, `SMTP_PORT`, `SMTP_USERNAME`, `SMTP_PASSWORD`, `SMTP_FROM_EMAIL`, `SMTP_USE_TLS` | For real password reset email | SMTP settings. Without them, password reset stays non-enumerating and no code is delivered. |
| `SMS_PROVIDER` | No | `demo` for local development; production must use `twilio` or `unavailable`. |
| `TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN`, `TWILIO_FROM_NUMBER` | For Twilio | Twilio credentials. Keep them only in the backend host environment. |
| `PHONE_VERIFICATION_OTP_EXPIRE_MINUTES` | No | Owner phone OTP lifetime. |
| `PHONE_VERIFICATION_MAX_ATTEMPTS` | No | Maximum incorrect phone OTP attempts. |

### Frontend

| Variable | Required | Purpose |
| --- | --- | --- |
| `NEXT_PUBLIC_API_URL` | Yes | Public browser URL of the FastAPI backend. Do not put private credentials in `NEXT_PUBLIC_*` variables. |

## Deployment

### Frontend on Vercel

1. Import the repository into Vercel.
2. Set the project root to `frontend/`.
3. Use the default Next.js build settings (`npm run build`).
4. Add `NEXT_PUBLIC_API_URL=https://<backend-domain>`.
5. Add the Vercel origin to backend `BACKEND_CORS_ORIGINS`.
6. Do not add Twilio, SMTP, database, JWT, or camera credentials to Vercel `NEXT_PUBLIC_*` variables. `NEXT_PUBLIC_API_URL` is intentionally public.
7. Deploy and verify registration, login, map loading, and owner dashboard API calls against the hosted backend over HTTPS.

The map uses OpenStreetMap tiles through Leaflet. Review OpenStreetMap tile usage and attribution requirements before a high-traffic launch.

### Backend on Render (or another ASGI host)

Create a Python web service with:

- Root directory: `backend/`
- Build command: `pip install -r requirements.txt`
- Start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
- Health check path: `/health`

This repository also includes [render.yaml](render.yaml). After the repository
is connected in Render, you can create a Blueprint from it to provision the API
and PostgreSQL together. Render will prompt for the two values marked
`sync: false`: set `BACKEND_CORS_ORIGINS` to the final Vercel origin and
`ALLOWED_HOSTS` to the final API hostname. The Blueprint generates `SECRET_KEY`
and keeps it out of the repository.

Provision PostgreSQL and set `DATABASE_URL` to an async SQLAlchemy URL using the `asyncpg` driver:

```text
postgresql+asyncpg://USER:PASSWORD@HOST:5432/DATABASE
```

Set a long random `SECRET_KEY`, the deployed frontend origin in `BACKEND_CORS_ORIGINS`, and SMTP/Twilio values only when those integrations are configured. Do not use the local SQLite file for a multi-instance hosted deployment.

Set `APP_ENV=production`, `ALLOWED_HOSTS` to the exact backend hostname(s), and use the host's managed HTTPS endpoint. The backend will refuse to start with a default/short secret, SQLite, wildcard CORS, wildcard hosts, non-HTTPS CORS origins, or demo SMS delivery. Production also disables the public Swagger/OpenAPI documentation endpoints. Keep provider quotas and spend limits enabled in Twilio/SMTP and any future AI provider dashboards.

The current application bootstraps tables with SQLAlchemy `create_all()` and contains SQLite compatibility migrations for the existing local database. Before a production rollout with an existing PostgreSQL schema, introduce and run versioned Alembic migrations; the repository does not yet contain a complete Alembic revision history.

## Verification commands

Backend:

```bash
cd backend
./.venv/bin/python -m pytest -q
```

Frontend:

```bash
cd frontend
npm run lint
npm run build
```

The QA suite covers registration/authentication, role restrictions, business/service/hours workflows, location radius filtering, occupancy updates, operations predictions, password reset behavior, AI engine behavior, camera consent, after-hours frame confirmation/deduplication, demo notification status, and cleanup of security data during business deletion.

## Security and privacy notes

See [SECURITY.md](SECURITY.md) for the deployment checklist, provider quota
controls, emergency key rotation, and leak-response runbook.

- Private provider keys are backend-only environment variables. The frontend exposes only `NEXT_PUBLIC_API_URL`; no Twilio, SMTP, database, JWT-signing, or AI-provider secret is bundled into browser JavaScript.
- CORS, host validation, HTTPS/HSTS headers, input bounds, no-store auth responses, hidden production API docs, and a production in-process rate limiter reduce accidental exposure and abusive request volume. The rate limiter is per process; multi-instance deployments also need a gateway/Redis limiter and provider-side quotas.
- If a future map or analytics provider requires a browser key, restrict it to the exact production HTTP referrer(s), enable only the APIs it needs, set provider quotas/budgets, and keep server keys separate.
- Rotate `SECRET_KEY`, SMTP, Twilio, and any future provider keys on a schedule and immediately revoke old or suspected-leaked keys. Do not commit `.env`, `.env.local`, or deployment exports; review secret-scanning alerts before merging.
- Camera passwords and RTSP URLs are intentionally not stored in Krowdly. They stay in the local worker environment.
- Raw video frames are not uploaded or written by the worker. The worker sends counts, confidence, health, and timestamps.
- Public endpoints expose business discovery, service, hours, current occupancy, and aggregate rule-based prediction data. Detailed occupancy history and camera records require the owning business-owner account. Raw camera frames are never exposed.
- Twilio is considered successful only after an HTTP 201 response with a provider message ID. Demo/unavailable/failed states are shown explicitly and are not reported as sent.
- Replace all development secrets before deployment and keep `.env` files out of version control.

## Known limitations

- Real CCTV accuracy still requires on-site validation. The worker uses YOLO person detection plus persistent ByteTrack IDs, but camera angle, lighting, occlusion, model choice, tracker behavior, and line placement affect results.
- AI occupancy currently reports a `0` waiting-time field; the dashboard's rule-based estimate uses the configured operations profile and stored occupancy history separately.
- Business-local timezone is not yet modeled. After-hours schedule evaluation treats the timestamp supplied by the worker as the business-local wall-clock time.
- The worker currently uses an owner JWT. A dedicated camera-worker credential/rotation flow is unfinished and should be implemented before broad deployment.
- SMS delivery has not been verified against a live Twilio account in this environment. Demo mode is the tested path.
- There is no background job queue for retries, alert delivery retries, or camera heartbeat reconciliation.
- Production PostgreSQL migration history, backups, retention policies, distributed rate limiting, provider quotas, monitoring, and audit-log export still need deployment-specific work.

## Unfinished integrations

- Live Twilio account and verified sender number.
- Production SMTP provider and deliverability/domain configuration.
- Dedicated worker authentication instead of a long-lived owner JWT.
- Versioned Alembic migrations for existing PostgreSQL installations.
- Production observability, alert delivery retry queue, and camera fleet monitoring.
- On-site accuracy calibration and acceptance testing for each camera.
