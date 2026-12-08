# Krowdly security runbook

## Required deployment settings

Backend secrets belong only in the backend host's protected environment:

- `APP_ENV=production`
- a fresh `SECRET_KEY` with at least 32 random characters
- PostgreSQL in `DATABASE_URL`
- exact HTTPS frontend origins in `BACKEND_CORS_ORIGINS`
- exact backend hostnames in `ALLOWED_HOSTS`
- `RATE_LIMIT_ENABLED=true`
- `SMS_PROVIDER=twilio` with protected Twilio credentials, or `SMS_PROVIDER=unavailable` if phone verification is not enabled yet

The backend refuses to start in production with the example secret, SQLite,
wildcard CORS, wildcard hosts, or non-HTTPS CORS origins.

Production does not expose Swagger, ReDoc, or the OpenAPI schema publicly.
Those endpoints remain available in local development for testing.

The frontend may expose only `NEXT_PUBLIC_API_URL`. Never put any of these in
Vercel `NEXT_PUBLIC_*` variables or browser code:

- `SECRET_KEY`
- `TWILIO_AUTH_TOKEN`, SMTP passwords, database URLs
- camera passwords or RTSP URLs
- credentials for a future AI or analytics provider

## Provider controls

For every provider used by a deployment:

1. Create a separate production credential rather than reusing a personal key.
2. Enable only the API products and actions Krowdly needs.
3. Add provider-side spend limits, quotas, and anomaly alerts.
4. Restrict browser keys by the exact production HTTP referrer(s). Krowdly's
   current map uses OpenStreetMap/Leaflet and does not require a browser API key.
5. Keep Twilio and SMTP credentials on the backend; do not send them to the
   browser or camera worker.

## Rotation and suspected leaks

1. Create the replacement key in the provider dashboard.
2. Update the backend host environment and restart/redeploy the service.
3. Confirm health, login, reset delivery, and alert delivery in demo or test
   mode before removing the old key.
4. Revoke/delete the old key immediately after the cutover. If it may have
   leaked, revoke it first and investigate provider usage and billing logs.
5. Search repository history and deployment logs for the leaked value; remove
   it from logs and history using the hosting provider's documented process.

Rotate `SECRET_KEY` only with a planned token-expiration window because doing
so invalidates existing JWTs. For an emergency, rotate it immediately and ask
users to sign in again.

## Abuse and billing safeguards

Production enables an in-process rate limiter for authentication/password reset,
nearby discovery, and camera/occupancy ingestion. It is a per-process guardrail,
not a replacement for a gateway or Redis-backed limiter when multiple backend
instances are running. Keep provider quotas and a spend alert enabled as the
second line of defense.

## Privacy checks

- CCTV video remains at the local worker; only anonymous counts, confidence,
  health, and timestamps are sent to the API.
- Camera credentials are not stored in Krowdly's database.
- Security SMS messages contain business name, time, and reason only; never
  footage or screenshots.
