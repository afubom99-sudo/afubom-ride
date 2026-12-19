# Google Sign-In and Phone Password Reset Implementation Guide

This document records the Google registration/sign-in implementation and remains the step-by-step plan for SMS phone verification and password recovery.

## 1. Current Project State

The project is a FastAPI + SQLAlchemy + Alembic backend and a plain JavaScript single-page frontend. Authentication routes are in `backend/app/api/v1/auth.py`; request/response models are in `backend/app/schemas.py`; SQLAlchemy entities are in `backend/app/models.py`; configuration is in `backend/app/core/config.py`; the auth UI and API calls are in `frontend/js/app.js`; shared fetch/session helpers are in `frontend/js/api.js`.

Already implemented:

- Phone-and-password registration and login. Login also accepts email in the phone field.
- Google sign-in and registration through Google Identity Services, with provider identities keyed by issuer and subject.
- Authenticated Google account linking after password reauthentication.
- Argon2 password hashing and Afubom-issued access/refresh JWTs.
- Email password reset with a six-digit, hashed, expiring, single-use code.
- Refresh-token records in the database.
- Alembic migrations and API tests in `backend/tests/test_api.py`.

Not implemented yet:

- SMS delivery or phone ownership verification.
- Phone-based password recovery. The existing forgot-password route accepts a phone-shaped identifier but only sends mail when the account has an email.

Security and rollout implications:

- `User.phone` is required and unique. Google registration collects it, but the phone is not verified; do not enable SMS recovery until phone verification is implemented.
- Google registrations receive an unguessable random Argon2 password hash, so password login is unavailable until the user completes the existing email reset process and chooses a password.
- Password reset currently does not revoke existing refresh tokens. Revoke them after either email or SMS reset.
- Existing users must not be marked phone-verified just because their phone is present in the database.
- The frontend stores access and refresh tokens in `localStorage`. Keep the existing token response format for this project change, but treat the current storage model as a separate security-hardening item; JavaScript-accessible tokens are exposed if an XSS bug occurs.
- `backend/.env.example` is referenced in the README but is not present in the workspace. `.gitignore` ignores `.env*`, so add an explicit exception before adding a safe template.

## 2. Recommended Design

Keep the existing account and session system. Google proves an identity; after the backend validates it, Afubom creates its own access and refresh tokens using the existing helpers in `backend/app/core/security.py`. Never use the Google ID token as the Afubom API access token.

Use the Google Identity Services web button and send its short-lived `credential` (ID token) to FastAPI over HTTPS. On the backend, validate signature, issuer, expiration, and the configured web-client audience using Google's maintained Python auth library. Identify a Google account by the pair `(issuer, subject)` from verified claims, not by email alone. Require a verified email claim for signup. Do not silently link a Google identity to an existing account merely because the email strings match; require the user to authenticate to the existing account before linking.

Use Twilio Verify for SMS phone verification and password-reset codes. Twilio issues and checks the code, so Afubom does not need to store an OTP. Normalize phone numbers to E.164 before database lookup or calls to Twilio. Only allow SMS password reset when the stored number has been verified.

For new accounts, verify the phone before creating the user. For existing accounts, leave `phone_verified_at` null until the signed-in user completes phone verification. Keep the existing email reset path as a fallback for existing users who have not yet verified a phone.

## 3. Target File Layout

Keep the current project layout and add only these focused modules:

```text
backend/
  app/
    api/v1/auth.py                    # Extend login, registration, recovery, linking routes
    core/config.py                    # Add Google and Twilio settings
    models.py                         # Nullable password hash, phone verification, identity model
    schemas.py                        # Auth request/response validation
    services/
      google_identity.py              # Verify Google ID tokens
      phone_verification.py           # Twilio Verify adapter and phone normalization
    db/migrations/versions/
      <revision>_google_phone_auth.py # Explicit reviewed Alembic migration
  tests/
    test_api.py                       # Extend API coverage; mock provider services
frontend/
  index.html                          # Load Google Identity Services client script
  js/app.js                           # Google button and phone verification states
  js/api.js                           # Continue using the same-origin API helper
docs/
  google-auth-and-phone-reset-guide.md
```

## 4. Provider and Local Setup

### 4.1 Google Cloud setup

1. In Google Cloud Console, create or select a project and configure the OAuth consent/branding screen.
2. Create an OAuth 2.0 client with application type **Web application**.
3. Add authorized JavaScript origins for local development, such as `http://localhost:8000` and `http://127.0.0.1:8000`, and the exact production origin. Add no paths to origins.
4. Use the resulting web client ID as `GOOGLE_OAUTH_CLIENT_ID`. It is a public identifier and may be sent to the browser. Do not add a Google client secret to this browser-based GIS credential flow.
5. Request only the basic identity claims required for sign-in (`openid`, `email`, `profile`). Keep production sign-in on HTTPS.

Google's current setup instructions: [Get your Google API client ID](https://developers.google.com/identity/gsi/web/guides/get-google-api-clientid).

### 4.2 Twilio Verify setup

1. Create a Twilio account and a Verify Service in the Twilio Console.
2. Confirm SMS deliverability, pricing, sender requirements, and coverage for Cameroon (`+237`) before choosing this provider for production. A trial account may only send to verified recipient numbers.
3. Create an API key/secret for the backend and record the Account SID, API key, API secret, and Verify Service SID in a password manager.
4. Do not expose Twilio credentials in HTML, JavaScript, API responses, logs, or Git.

Twilio's docs: [Start a verification](https://www.twilio.com/docs/verify/api/verification) and [check a verification](https://www.twilio.com/docs/verify/api/verification-check).

### 4.3 Python dependencies

Use the backend virtual environment described in the project README, then install the provider and phone-number libraries:

```powershell
cd backend
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pip install google-auth twilio phonenumbers
```

After selecting and testing versions, pin the three new dependencies in `backend/requirements.txt`, root `requirements.txt` if it remains a duplicate dependency list, and `pyproject.toml`. Keep dependency lists consistent; the current root and backend lists already have a small version difference for `psycopg`.

### 4.4 Environment variables

Add these fields to `Settings` in `backend/app/core/config.py`:

| Variable | Secret? | Purpose |
| --- | --- | --- |
| `GOOGLE_OAUTH_CLIENT_ID` | No | Web client ID used by GIS and as the backend ID-token audience |
| `TWILIO_ACCOUNT_SID` | Yes | Twilio account identifier used by the backend SDK |
| `TWILIO_API_KEY` | Yes | Backend API key username |
| `TWILIO_API_SECRET` | Yes | Backend API key secret |
| `TWILIO_VERIFY_SERVICE_SID` | Yes/config-only | Verify Service used for all SMS code operations |

Use `SecretStr` for Twilio credentials. Add a committed `backend/.env.example` containing variable names and empty/sample placeholders only, and add an exception such as `!.env.example` after the `.env*` ignore rule in `.gitignore`. Keep the real `backend/.env` and production environment variables untracked. Configure production values in Vercel Environment Variables; never read credentials out of or paste credentials into this guide.

When extending `/api/v1/public/config` in `backend/app/main.py`, expose only `google_oauth_client_id`. Never return Twilio values or any provider secret.

Example local-only `.env` shape (replace placeholders locally; do not commit real values):

```dotenv
APP_ENV=development
GOOGLE_OAUTH_CLIENT_ID=your-web-client-id.apps.googleusercontent.com
TWILIO_ACCOUNT_SID=ACxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
TWILIO_API_KEY=SKxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
TWILIO_API_SECRET=replace-with-secret
TWILIO_VERIFY_SERVICE_SID=VAxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
```

## 5. Data Model and Migration

Update `backend/app/models.py`:

1. Change `User.password_hash` to nullable so federated-only accounts can exist. Update annotations to `Mapped[str | None]`.
2. Add nullable timezone-aware `User.phone_verified_at`. `NULL` means the phone has not been proven to belong to the user.
3. Add a `FederatedIdentity` model with `id`, `user_id` foreign key, `issuer`, `subject`, `email_at_link` (optional audit/display snapshot), and `created_at`.
4. Add a unique constraint on `(issuer, subject)` so one Google account cannot attach to two Afubom users. Add an index on `user_id`; optionally enforce one identity per issuer per user with a unique `(user_id, issuer)` constraint.
5. Store Google issuer consistently as `https://accounts.google.com`; store the verified `sub` as `subject`. Do not treat email or display name as a stable provider identifier.

Update all password-hash call sites: `backend/app/api/v1/auth.py`, `backend/app/core/security.py`, and `backend/app/bootstrap_admin.py` as needed. Password login must safely fail with the existing generic invalid-credentials message when `password_hash` is null. A Google-only account can acquire a local password later through the verified phone recovery/reset flow if product policy allows it.

Create a new migration; do not edit the initial migration after it has been applied anywhere:

```powershell
cd backend
$env:PYTHONPATH = (Resolve-Path .\app).Path
python -m alembic revision --autogenerate -m "add google identities and verified phones"
```

Review the generated migration manually. Confirm it makes `users.password_hash` nullable, adds `phone_verified_at`, creates `federated_identities`, and creates the intended uniqueness/index constraints. Verify the downgrade path. Existing users must retain their current password hash and get `phone_verified_at = NULL`; do not backfill verified timestamps from existing phone values.

Run the migration locally first:

```powershell
python -m alembic upgrade head
python -m alembic current
```

For production, back up PostgreSQL and follow the existing README's instructions for an already-populated or unversioned database. In particular, do not blindly run `upgrade head` against a live unversioned schema; inspect it and use `alembic check` / `stamp head` only when the README's conditions are satisfied. Alembic's reference: [Tutorial and migration workflow](https://alembic.sqlalchemy.org/en/latest/tutorial.html).

## 6. Backend Implementation

### 6.1 Google ID-token service

Create `backend/app/services/google_identity.py`. Use Google's maintained library rather than decoding JWT claims manually:

```python
from google.auth.transport import requests as google_requests
from google.oauth2 import id_token

from backend.app.core.config import get_settings


def verify_google_credential(credential: str) -> dict:
    settings = get_settings()
    if not settings.google_oauth_client_id:
        raise ValueError("Google sign-in is not configured")

    claims = id_token.verify_oauth2_token(
        credential,
        google_requests.Request(),
        settings.google_oauth_client_id,
    )
    if claims.get("iss") not in {"accounts.google.com", "https://accounts.google.com"}:
        raise ValueError("Invalid Google issuer")
    if claims.get("email_verified") is not True or not claims.get("sub"):
        raise ValueError("Google account does not have a verified email")
    return claims
```

Catch token/network/validation errors at the route boundary and return a generic `401`; never log the raw credential. Google's library validates the token signature and key claims; the configured web client ID must match the token's audience. See [Google backend ID-token verification](https://developers.google.com/identity/gsi/web/guides/verify-google-id-token).

### 6.2 Phone verification service

Create `backend/app/services/phone_verification.py` to centralize normalization and Twilio calls. Use `phonenumbers.parse(value, "CM")` for user-entered Cameroon local numbers or an explicit selected region, validate with `is_valid_number`, then persist/use `format_number(..., PhoneNumberFormat.E164)`. Do not build E.164 by merely stripping punctuation.

Initialize Twilio with server settings and the Verify Service SID. The service needs two operations:

- `start_sms(phone_e164)`: call `client.verify.v2.services(service_sid).verifications.create(to=phone_e164, channel="sms")`.
- `check_sms(phone_e164, code)`: call `.verification_checks.create(to=phone_e164, code=code)` and accept only `status == "approved"`.

Use provider exceptions to return a generic user-facing response; record a safe operational error without phone, OTP, credentials, or raw provider response. Keep SDK calls in this service so tests can mock them and a provider can later be replaced.

### 6.3 API behavior and contracts

Extend the existing auth router in `backend/app/api/v1/auth.py` and schemas in `backend/app/schemas.py`. Keep all new routes under `/api/v1/auth`.

| Route | Request fields | Behavior |
| --- | --- | --- |
| `POST /phone/registration/start` | `phone` | Normalize and start SMS verification. Do not create a user yet. Return a generic response. |
| `POST /register` | existing fields plus `phone_verification_code` | Verify phone with Twilio before creating a password account. Save E.164 phone and `phone_verified_at=utc_now()`. Continue returning `201 UserResponse` or update the UI contract consistently. |
| `POST /google` | `credential` | Verify Google token. If `(issuer, sub)` is linked, issue Afubom access/refresh tokens. For a new identity, return a registration-required response without creating an account or a session. |
| `POST /google/register` | `credential`, `phone`, `phone_verification_code` | Re-verify the Google credential; require verified email; verify phone with Twilio; ensure email and phone are not already claimed; create `User` and `FederatedIdentity` in one DB transaction; issue Afubom tokens. |
| `POST /google/link` | authenticated session plus `credential` | Require an authenticated existing user and recent reauthentication; validate the Google token and ensure the identity is not linked elsewhere; insert the identity. Never auto-link by email match. |
| `POST /phone/verification/start` | authenticated user | Start a verification to the current or newly proposed phone. Do not change the stored phone until the code is approved. |
| `POST /phone/verification/confirm` | authenticated user, `phone`, `code` | Verify code, check phone uniqueness, then save normalized phone and `phone_verified_at`. |
| Existing `POST /forgot-password` | `identifier` | If identifier is a verified phone, start SMS verification. If identifier is an email, preserve the current email code behavior. Always return the same generic message whether the account exists or not. |
| Existing `POST /reset-password` | `identifier`, `code`, `new_password` | For verified phone, ask Twilio to check the code; for email, retain the hashed local reset-code check. On success hash the new password, revoke every active `RefreshToken` for the user, invalidate pending email reset codes, commit, and require a fresh login. |

For registration and recovery, use generic user-facing messages and comparable response behavior to reduce account/phone enumeration. Apply application-level rate limits by IP and by a keyed hash of phone/account, plus provider limits. Do not lock an account just because somebody requests a reset. Keep API details generic and do not send SMS before validating basic input and rate limits.

Because Twilio Verify approves and consumes a code, do not make a separate public “verified=true” endpoint that trusts the browser. The backend must call Twilio's check endpoint itself and only then mutate the user. If a database failure occurs after an approved code, tell the user to request a fresh code and retry.

The local email reset keeps using `PasswordResetCode`, with a cryptographically random code hashed at rest, expiry, and one-time use. Phone OTPs must not be stored by Afubom; Twilio owns that lifecycle. OWASP guidance covers generic responses, rate limiting, one-time/expiring recovery codes, and session invalidation: [Forgot Password Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Forgot_Password_Cheat_Sheet.html).

### 6.4 Session handling

For Google login and Google registration, issue tokens using `create_access_token`, `create_refresh_token`, and the existing `RefreshToken` table exactly as the password login does. Store refresh tokens with `expires_at` and preserve current refresh rotation behavior. Return the existing `TokenResponse` shape so `saveSession()` continues to work.

When a password is reset, revoke all active refresh-token rows for the user in the same database transaction. Do not return an authenticated session from the reset endpoint; the user signs in again. Consider notifying the user through an already verified channel after a successful reset.

## 7. Frontend Implementation

### 7.1 Load and configure Google Identity Services

In `frontend/index.html`, load Google's official GIS client script asynchronously:

```html
<script src="https://accounts.google.com/gsi/client" async></script>
```

Fetch the public config from `/api/v1/public/config` and initialize the GIS button with `google_oauth_client_id`. Do not put a server secret in frontend code. Add a clearly labeled Google button in `authPage()` in `frontend/js/app.js` for both sign-in and registration states.

The GIS callback receives a credential. Send it in a JSON POST through the existing `api()` helper. On a successful login/registration, call `saveSession(session)`, call `getMe()`, then `routeByRole(user)` as the password flow does. On registration-required response, show the phone-entry/verification state and retain the Google credential only in in-memory page state while the user completes the flow; do not put it in `localStorage`, a URL, or logs. Re-submit it to `/auth/google/register` after SMS verification.

Use `aria-live` feedback for send/verify errors, disable submit while requests are running, and allow users to return to the sign-in form. Update the copy in the existing forgot-password state so phone and email behavior is accurate. The existing auth form already has fields for a six-digit code and new password, so reuse those where practical rather than adding a second parallel reset form.

Google's setup doc includes authorized origins and supported GIS loading: [Get a client ID](https://developers.google.com/identity/gsi/web/guides/get-google-api-clientid).

### 7.2 Phone sign-up and recovery screens

Change the local registration UI into two steps: account details + phone, send code, then code confirmation + create account. Do not submit a password until the final register request, and do not log form data. Add a phone verification action to the signed-in profile for existing users; this is needed to roll out SMS reset to legacy accounts.

For forgot password, keep the same two-step UI: identifier, then code and new password. The backend selects SMS only for a verified phone; it selects the existing email path for email identifiers. Make the response text generic, e.g. “If an account matches, instructions have been sent.” Do not reveal whether a phone or email is registered.

## 8. Test Plan

Mock `google_identity.verify_google_credential` and `phone_verification.start_sms` / `check_sms` in API tests. Never call Google or Twilio from unit tests. Use an isolated test database as the current `backend/tests/test_api.py` does.

Add or extend tests for:

- Valid Google ID token for a known `(issuer, sub)` signs in and returns Afubom tokens; `/auth/me` succeeds with the access token.
- Unknown Google identity does not create an account or issue a session until phone verification completes.
- Invalid token, wrong audience, missing subject, or unverified email is rejected.
- Same verified Google identity cannot be attached to a second account; same email alone does not auto-link; authenticated explicit linking works.
- Registration normalizes phone, requires an approved OTP, enforces unique phone/email, and stores `phone_verified_at` only after OTP approval.
- Existing users remain unverified after migration and can verify their phone while signed in.
- Password reset sends no SMS to unknown or unverified numbers, always returns a generic request response, rejects wrong/expired OTPs, accepts an approved OTP once, hashes the new password, and revokes existing refresh tokens.
- Existing email reset still works, email reset codes remain hashed/expiring/single-use, and it also revokes refresh tokens.
- Google-only users have a null password hash and cannot pass password login until they set one through an allowed recovery/password-setup path.
- Provider outage returns a generic error, does not create an account, and does not leak provider credentials/OTP in logs or responses.

Run the existing suite from the backend directory:

```powershell
cd backend
$env:PYTHONPATH = (Resolve-Path .\app).Path
python -m pytest -q
```

Then manually test in a local browser using Google test users and Twilio test/verified numbers, and verify database state and refresh-token revocation. Test production-origin Google configuration separately; localhost and production origins must be listed exactly in Cloud Console.

## 9. Rollout and Deployment Checklist

1. Back up the production PostgreSQL database and test migration on a copy.
2. Deploy configuration and dependencies, then run the reviewed Alembic migration using the existing production migration process.
3. Configure `GOOGLE_OAUTH_CLIENT_ID` and Twilio credentials in Vercel Production and Preview only where needed. Keep production credentials separate from development.
4. Confirm the production website origin is authorized in Google Cloud; require HTTPS.
5. Deploy backend and frontend together (this repo serves the frontend from FastAPI/Vercel); check `/api/v1/health`, `/api/v1/public/config`, and `/docs`.
6. Test Google sign-in, new Google registration with SMS verification, password registration with SMS verification, verified-phone reset, email reset, refresh, logout, and account linking.
7. Ask existing users to sign in and verify their phone before relying on SMS recovery. Keep email reset/support recovery available during this transition. Never infer verification from an existing stored number.
8. Review Twilio Verify logs and application auth events. Redact phone numbers where practical and never log credentials, passwords, reset codes, Google ID tokens, or Twilio secrets.
9. Monitor OTP send volume/cost, failed checks, provider errors, and unusual login/reset activity. Configure alerts and a support process for users who lose both phone and email access.

## 10. Security Review Checklist

- [ ] Only Google ID tokens are accepted; backend validates them with Google Auth library and exact client-ID audience.
- [ ] Identity key is `(issuer, subject)`; no email-only auto-linking.
- [ ] Google claims and Twilio codes are sent only over HTTPS and never logged.
- [ ] Phone values are normalized to E.164 and verified before SMS recovery is enabled.
- [ ] SMS send, OTP check, login, and reset endpoints have rate limits and generic responses.
- [ ] Reset codes are single-use; password reset revokes refresh tokens and does not auto-login.
- [ ] Google-only accounts cannot bypass password checks; nullable password hashes are handled at every call site.
- [ ] Twilio credentials stay server-side; only Google client ID is public.
- [ ] Migration is reviewed, backed up, and tested against the existing production schema before release.
- [ ] Existing accounts are not silently marked verified and have a clear email/support recovery path.
- [ ] Google account linking requires an authenticated, recently reauthenticated Afubom session.
- [ ] Current localStorage token storage risk is tracked separately and considered before broadening auth use to additional clients.

## 11. Sources

- Google Identity Services, [Get your Google API client ID](https://developers.google.com/identity/gsi/web/guides/get-google-api-clientid).
- Google Identity Services, [Verify Google ID tokens on your server](https://developers.google.com/identity/gsi/web/guides/verify-google-id-token).
- Twilio Verify, [Create/start a verification](https://www.twilio.com/docs/verify/api/verification).
- Twilio Verify, [Check a verification code](https://www.twilio.com/docs/verify/api/verification-check).
- OWASP, [Forgot Password Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Forgot_Password_Cheat_Sheet.html).
- OWASP, [Authentication Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Authentication_Cheat_Sheet.html), including OIDC token validation and secure federated account linking.
- Alembic, [Tutorial and migration workflow](https://alembic.sqlalchemy.org/en/latest/tutorial.html).
- Google Auth Library for Python, [ID-token verification API](https://google-auth.readthedocs.io/en/latest/reference/google.oauth2.id_token.html).
- `phonenumbers` Python library, [Project documentation](https://github.com/daviddrysdale/python-phonenumbers).

Provider APIs, account-console labels, and regional SMS rules can change. Recheck the vendor docs and Cameroon delivery/compliance requirements immediately before production rollout.
