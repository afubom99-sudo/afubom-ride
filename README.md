# Afubom ride

A modular FastAPI and PostgreSQL platform for motorcycle transportation and local delivery in Bamenda, Cameroon.

## MVP Features

- Customer and rider account registration
- Argon2 passwords and JWT authentication
- Rider applications and admin approval
- Backend-controlled XAF fare estimates
- Idempotent booking creation
- Concurrency-aware rider assignment
- Booking state transitions and owner-level authorization
- Rider availability and location recording
- Customer, rider, and admin interfaces

## Local Development

### Windows PowerShell

```powershell
cd backend
py -m venv .venv
.\\.venv\\Scripts\\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
$env:PYTHONPATH = (Resolve-Path .\app).Path
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Open `http://127.0.0.1:8000`.

The default SQLite database is suitable for local development. Use PostgreSQL for production.

## Production on Vercel

Set these variables for the Vercel Production environment. Keep credentials in Vercel Environment Variables, not in Git:

- `APP_ENV=production`
- `DATABASE_URL` set to the connection URL for a managed PostgreSQL database
- `JWT_SECRET` set to a unique random value of at least 32 characters
- `ALLOWED_ORIGINS` set to the production frontend origin, such as `https://afubom-ride.vercel.app`
- `GOOGLE_OAUTH_CLIENT_ID` set to the Google OAuth **Web application** client ID (public configuration, not a secret)

To enable Google sign-in, create a Web application OAuth client in Google Cloud and add the exact local and production origins under **Authorized JavaScript origins** (for example `http://127.0.0.1:8000` and `https://afubom-ride.vercel.app`). Set `GOOGLE_OAUTH_CLIENT_ID` in the local backend environment and Vercel. Do not add a Google client secret to this GIS flow. New Google accounts must also provide the phone number required by Afubom ride; Google sign-in does not verify phone ownership.

The production app refuses SQLite and missing secrets. It does not create tables at startup. Vercel uses a no-pool SQLAlchemy engine to avoid retaining connections between serverless invocations; other PostgreSQL environments use a small bounded pool.

Before deploying against a new, empty PostgreSQL database, set the same database URL in a private local environment or untracked `backend/.env`, then run:

```powershell
cd backend
$env:PYTHONPATH = (Resolve-Path .\app).Path
python -m alembic upgrade head
```

If the database already has tables created by an earlier release, take a backup and run `python -m alembic check` to compare the live schema with the models. Only if it reports no pending changes, mark it as migrated with `python -m alembic stamp head`; this records the revision without changing tables. Do not run `upgrade head` against an existing unversioned schema without reviewing it first.

The database health check is available at `/api/v1/health`. It returns HTTP 503 with a generic database status when the database cannot be reached.

### Docker Compose

Run Compose from the workspace root:

```powershell
cd backend
Copy-Item .env.example .env
docker compose up --build
```

Open `http://127.0.0.1:8000`.

### Bootstrap an administrator

Set `BOOTSTRAP_ADMIN_PHONE` and `BOOTSTRAP_ADMIN_PASSWORD` in the environment, then run:

```powershell
cd backend
python -m app.bootstrap_admin
```

Use a unique password of at least 12 characters. Remove or securely protect bootstrap variables after provisioning.

## Tests

```powershell
cd backend
$env:PYTHONPATH = (Resolve-Path .\app).Path
python -m pytest -q
```

## API Documentation

Open `http://127.0.0.1:8000/docs` for interactive OpenAPI documentation.

## Bamenda Map and Street Search

The booking form searches AfuRide's Bamenda location resolver first, then falls back to map-provider data for streets and landmarks it does not recognize. Users may also choose points on the map, use their current location after granting browser permission, or enter coordinates manually.

- By default, the map uses Leaflet with OpenStreetMap street tiles and Esri World Imagery for satellite view; required map attribution is displayed. Search terms are sent to the public Photon service. These external map and geocoding endpoints are best-effort, not an SLA-backed production service. Review provider terms for production traffic and configure commercial or hosted providers as needed.
- Fare estimates and booking totals use the server-side OSRM road distance and duration when available. If routing is unavailable, the estimate falls back to straight-line distance and is labeled approximate. The public OSRM demo service is best-effort and should be replaced with a dedicated routing provider for production traffic.
- To use Google Maps, set `GOOGLE_MAPS_BROWSER_KEY` in `backend/.env`. Enable the Maps JavaScript API and configure billing in Google Cloud. Location suggestions continue to use AfuRide's Bamenda resolver, with Photon as a fallback. The browser key is necessarily visible to users; restrict it by website referrer and API allowlist. Do not use a server API key here.
- No provider can guarantee a complete list of every street or informal local landmark. Place coverage and spelling may vary. Users can select a point directly or enter coordinates when a match is missing.
- Browser geolocation requires the user’s permission and a secure context (HTTPS in production; localhost is allowed for development).

## Security Notes

- Set a strong unique `JWT_SECRET` in production.
- Use HTTPS and a restricted CORS origin list.
- Do not commit `.env` files or payment credentials.
- Use managed PostgreSQL and private object storage for rider documents.
- The configured XAF base, per-kilometre, and minimum fares are development prices, not approved market rates. Replace them with the business-approved fare schedule before production.
