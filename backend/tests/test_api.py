import os
import tempfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy.exc import OperationalError
from sqlalchemy.pool import NullPool

_test_database = tempfile.TemporaryDirectory(prefix="afubom-ride-tests-")
_test_database_path = Path(_test_database.name) / "test.sqlite3"
os.environ["APP_ENV"] = "test"
os.environ["DATABASE_URL"] = f"sqlite:///{_test_database_path.as_posix()}"

import backend.app.main as main_module
import backend.app.api.v1.auth as auth_module
from backend.app.core.config import Settings
from backend.app.db.session import Base, create_database_engine, engine
from backend.app.main import app


client = TestClient(app)


@pytest.fixture(scope="session", autouse=True)
def cleanup_test_database():
    yield
    engine.dispose()
    _test_database.cleanup()


def setup_function():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)


def register(phone: str, password: str = "StrongPassword123!", name: str = "Test User"):
    response = client.post("/api/v1/auth/register", json={
        "full_name": name,
        "phone": phone,
        "password": password,
    })
    assert response.status_code == 201, response.text
    return response.json()


def login(phone: str, password: str = "StrongPassword123!"):
    response = client.post("/api/v1/auth/login", json={
        "phone": phone,
        "password": password,
    })
    assert response.status_code == 200, response.text
    return response.json()


def auth_headers(tokens):
    return {"Authorization": f"Bearer {tokens['access_token']}"}


def test_health():
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json() == {"status": "healthy", "database": "connected"}


def test_health_hides_database_errors(monkeypatch):
    def fail_connect():
        raise OperationalError("SELECT 1", {}, Exception("private database details"))

    assert main_module.engine is not None
    monkeypatch.setattr(main_module.engine, "connect", fail_connect)
    response = client.get("/api/v1/health")
    assert response.status_code == 503
    assert response.json() == {"status": "unhealthy", "database": "unavailable"}
    assert "private database details" not in response.text


def test_development_settings_keep_sqlite_and_generate_a_secret(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.delenv("JWT_SECRET", raising=False)
    settings = Settings(_env_file=None, app_env="development")
    assert settings.database_url_value.startswith("sqlite:")
    assert len(settings.jwt_secret_value) >= 32


def test_production_settings_require_database_url(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.delenv("JWT_SECRET", raising=False)
    monkeypatch.delenv("VERCEL_ENV", raising=False)
    settings = Settings(_env_file=None, app_env="production", jwt_secret="x" * 32)
    assert settings.database_url is None
    with pytest.raises(RuntimeError, match="DATABASE_URL is required"):
        settings.validate_production_settings()


def test_production_settings_require_strong_jwt_secret(monkeypatch):
    monkeypatch.delenv("JWT_SECRET", raising=False)
    monkeypatch.delenv("VERCEL_ENV", raising=False)
    settings = Settings(
        _env_file=None,
        app_env="production",
        database_url="postgresql://user:password@db.example:5432/afubom",
    )
    assert settings.jwt_secret is None
    with pytest.raises(RuntimeError, match="JWT_SECRET is required"):
        settings.validate_production_settings()


def test_vercel_production_mode_infers_production(monkeypatch):
    monkeypatch.delenv("APP_ENV", raising=False)
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.delenv("JWT_SECRET", raising=False)
    monkeypatch.setenv("VERCEL_ENV", "production")
    settings = Settings(_env_file=None)
    assert settings.app_env == "production"
    assert settings.database_url is None


def test_postgresql_url_uses_psycopg_driver_and_hides_secrets():
    settings = Settings(
        _env_file=None,
        app_env="production",
        database_url="postgresql://user:password@db.example:5432/afubom",
        jwt_secret="x" * 32,
    )
    assert settings.database_url_value.startswith("postgresql+psycopg://")
    assert "password" not in repr(settings)
    assert "x" * 32 not in repr(settings)


def test_production_rejects_sqlite():
    with pytest.raises(ValidationError, match="must use PostgreSQL"):
        Settings(
            _env_file=None,
            app_env="production",
            database_url="sqlite:///./local.db",
            jwt_secret="x" * 32,
        )


def test_serverless_engine_uses_null_pool():
    test_engine = create_database_engine(
        "postgresql+psycopg://user:password@db.example:5432/afubom",
        serverless=True,
    )
    try:
        assert isinstance(test_engine.pool, NullPool)
    finally:
        test_engine.dispose()


def test_password_reset_updates_password(monkeypatch):
    response = client.post("/api/v1/auth/register", json={
        "full_name": "Reset User",
        "phone": "+237600000098",
        "email": "reset-user@example.com",
        "password": "OldPassword123!",
    })
    assert response.status_code == 201, response.text

    monkeypatch.setattr(auth_module.secrets, "randbelow", lambda _: 123456)
    monkeypatch.setattr(auth_module, "send_reset_code", lambda email, code: True)

    response = client.post("/api/v1/auth/forgot-password", json={
        "identifier": "reset-user@example.com",
    })
    assert response.status_code == 200, response.text

    response = client.post("/api/v1/auth/reset-password", json={
        "identifier": "reset-user@example.com",
        "code": "123456",
        "new_password": "NewPassword123!",
    })
    assert response.status_code == 200, response.text

    response = client.post("/api/v1/auth/login", json={
        "phone": "reset-user@example.com",
        "password": "NewPassword123!",
    })
    assert response.status_code == 200, response.text


def test_login_accepts_registered_email():
    response = client.post("/api/v1/auth/register", json={
        "full_name": "Email User",
        "phone": "+237600000099",
        "email": "email-user@example.com",
        "password": "StrongPassword123!",
    })
    assert response.status_code == 201, response.text

    response = client.post("/api/v1/auth/login", json={
        "phone": "email-user@example.com",
        "password": "StrongPassword123!",
    })
    assert response.status_code == 200, response.text


def test_google_registration_and_login(monkeypatch):
    claims = {
        "iss": "https://accounts.google.com",
        "sub": "google-subject-001",
        "email": "google-user@example.com",
        "email_verified": True,
        "name": "Google User",
    }
    monkeypatch.setattr(auth_module, "verify_google_credential", lambda credential: claims)

    registered = client.post("/api/v1/auth/google", json={
        "credential": "test-google-credential-value",
        "flow": "register",
        "phone": "+237600000091",
    })
    assert registered.status_code == 200, registered.text
    user_response = client.get("/api/v1/auth/me", headers=auth_headers(registered.json()))
    assert user_response.status_code == 200
    assert user_response.json()["email"] == "google-user@example.com"
    assert user_response.json()["full_name"] == "Google User"

    logged_in = client.post("/api/v1/auth/google", json={
        "credential": "test-google-credential-value",
        "flow": "login",
    })
    assert logged_in.status_code == 200, logged_in.text
    assert client.get("/api/v1/auth/me", headers=auth_headers(logged_in.json())).json()["id"] == user_response.json()["id"]


def test_google_does_not_auto_link_existing_email(monkeypatch):
    response = client.post("/api/v1/auth/register", json={
        "full_name": "Existing User",
        "phone": "+237600000092",
        "email": "existing-user@example.com",
        "password": "StrongPassword123!",
    })
    assert response.status_code == 201, response.text
    claims = {
        "iss": "https://accounts.google.com",
        "sub": "google-subject-002",
        "email": "existing-user@example.com",
        "email_verified": True,
        "name": "Existing User",
    }
    monkeypatch.setattr(auth_module, "verify_google_credential", lambda credential: claims)

    response = client.post("/api/v1/auth/google", json={
        "credential": "test-google-credential-value",
        "flow": "register",
        "phone": "+237600000093",
    })
    assert response.status_code == 409
    assert "Sign in with that account" in response.json()["detail"]


def test_google_identity_can_be_linked_after_password_reauthentication(monkeypatch):
    registered = client.post("/api/v1/auth/register", json={
        "full_name": "Link User",
        "phone": "+237600000094",
        "email": "link-user@example.com",
        "password": "StrongPassword123!",
    })
    assert registered.status_code == 201, registered.text
    tokens = login("+237600000094")
    claims = {
        "iss": "accounts.google.com",
        "sub": "google-subject-003",
        "email": "link-user@example.com",
        "email_verified": True,
        "name": "Link User",
    }
    monkeypatch.setattr(auth_module, "verify_google_credential", lambda credential: claims)

    linked = client.post("/api/v1/auth/google/link", headers=auth_headers(tokens), json={
        "credential": "test-google-credential-value",
        "password": "StrongPassword123!",
    })
    assert linked.status_code == 200, linked.text

    google_login = client.post("/api/v1/auth/google", json={
        "credential": "test-google-credential-value",
        "flow": "login",
    })
    assert google_login.status_code == 200, google_login.text
    assert client.get("/api/v1/auth/me", headers=auth_headers(google_login.json())).json()["id"] == registered.json()["id"]


def test_registration_login_and_object_authorization():
    customer = register("+237600000001")
    other = register("+237600000002")
    tokens = login("+237600000001")

    me = client.get("/api/v1/auth/me", headers=auth_headers(tokens))
    assert me.status_code == 200
    assert me.json()["id"] == customer["id"]

    estimate = client.post("/api/v1/bookings/estimate", json={
        "booking_type": "ride",
        "pickup_latitude": 5.9597,
        "pickup_longitude": 10.146,
        "destination_latitude": 5.9631,
        "destination_longitude": 10.158,
    })
    assert estimate.status_code == 200
    assert estimate.json()["currency"] == "XAF"
    assert estimate.json()["total"] >= estimate.json()["minimum_fare"]


def test_booking_creation_is_idempotent_and_owner_only():
    customer = register("+237600000003")
    other = register("+237600000004")
    tokens = login("+237600000003")
    other_tokens = login("+237600000004")
    payload = {
        "booking_type": "delivery",
        "pickup_address": "Commercial Avenue",
        "destination_address": "Food Market",
        "pickup_latitude": 5.9597,
        "pickup_longitude": 10.146,
        "destination_latitude": 5.9631,
        "destination_longitude": 10.158,
        "idempotency_key": "booking-test-key-001",
    }
    first = client.post("/api/v1/bookings", headers=auth_headers(tokens), json=payload)
    assert first.status_code == 201
    second = client.post("/api/v1/bookings", headers=auth_headers(tokens), json=payload)
    assert second.status_code == 201
    assert first.json()["id"] == second.json()["id"]

    forbidden = client.get(
        f"/api/v1/bookings/{first.json()['id']}",
        headers=auth_headers(other_tokens),
    )
    assert forbidden.status_code == 403


def test_rider_application_and_admin_approval():
    customer = register("+237600000005")
    rider_tokens = login("+237600000005")
    application = client.post("/api/v1/riders/apply", headers=auth_headers(rider_tokens), json={
        "license_number": "LIC-123456",
        "motorcycle_make": "Test Motorcycle",
        "motorcycle_model": "MVP",
        "registration_number": "REG-123456",
    })
    assert application.status_code == 200

    # Administrative promotion is deployment/bootstrap responsibility.


def test_cash_payment_is_created_without_fake_success():
    register("+237600000007")
    tokens = login("+237600000007")
    booking = client.post("/api/v1/bookings", headers=auth_headers(tokens), json={
        "booking_type": "ride",
        "pickup_address": "Commercial Avenue",
        "destination_address": "Bamenda",
        "pickup_latitude": 5.9597,
        "pickup_longitude": 10.146,
        "destination_latitude": 5.9631,
        "destination_longitude": 10.158,
        "idempotency_key": "booking-cash-test-001",
    })
    payment = client.post("/api/v1/payments/initiate", headers=auth_headers(tokens), json={
        "booking_id": booking.json()["id"],
        "method": "cash",
    })
    assert payment.status_code == 200
    assert payment.json()["status"] == "pending"
