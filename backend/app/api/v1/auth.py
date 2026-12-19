from datetime import datetime, timedelta, timezone
import hashlib
import secrets

import httpx

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.app.api.dependencies import get_current_user
from backend.app.core.config import get_settings
from backend.app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from backend.app.db.session import get_db
from backend.app.models import AccountStatus, FederatedIdentity, PasswordResetCode, RefreshToken, User
from backend.app.schemas import (
    ForgotPasswordRequest,
    GoogleAuthRequest,
    GoogleLinkRequest,
    LoginRequest,
    RefreshRequest,
    RegisterRequest,
    ResetPasswordRequest,
    TokenResponse,
    UserResponse,
)
from backend.app.services.google_identity import (
    GOOGLE_ISSUER,
    GoogleIdentityNotConfigured,
    verify_google_credential,
)


router = APIRouter(prefix="/auth", tags=["Authentication"])


def issue_session(user: User, db: Session) -> TokenResponse:
    settings = get_settings()
    access = create_access_token(user.id, user.role.value)
    refresh = create_refresh_token(user.id)
    db.add(RefreshToken(
        user_id=user.id,
        token=refresh,
        expires_at=datetime.now(timezone.utc) + timedelta(days=settings.refresh_token_days),
    ))
    return TokenResponse(access_token=access, refresh_token=refresh)


def verify_google_request(credential: str) -> dict:
    try:
        return verify_google_credential(credential)
    except GoogleIdentityNotConfigured as exc:
        raise HTTPException(status_code=503, detail="Google sign-in is not configured") from exc
    except ValueError as exc:
        raise HTTPException(status_code=401, detail="Invalid Google credential") from exc


def send_reset_code(email: str, code: str) -> bool:
    settings = get_settings()
    if not settings.resend_api_key:
        return False
    response = httpx.post(
        "https://api.resend.com/emails",
        headers={"Authorization": f"Bearer {settings.resend_api_key.get_secret_value()}"},
        json={
            "from": settings.email_from,
            "to": [email],
            "subject": "Your Afubom Ride password reset code",
            "text": f"Your password reset code is {code}. It expires in 15 minutes.",
        },
        timeout=10,
    )
    return response.is_success


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    if db.scalar(select(User).where(User.phone == payload.phone)):
        raise HTTPException(status_code=409, detail="A user with this phone number already exists")
    if payload.email and db.scalar(select(User).where(User.email == payload.email)):
        raise HTTPException(status_code=409, detail="A user with this email already exists")
    user = User(
        full_name=payload.full_name,
        phone=payload.phone,
        email=str(payload.email) if payload.email else None,
        password_hash=hash_password(payload.password),
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    identifier = payload.phone.strip()
    user = db.scalar(select(User).where(or_(User.phone == identifier, User.email == identifier)))
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Incorrect phone number or password")
    tokens = issue_session(user, db)
    db.commit()
    return tokens


@router.post("/google", response_model=TokenResponse)
def google_auth(payload: GoogleAuthRequest, db: Session = Depends(get_db)):
    claims = verify_google_request(payload.credential)
    subject = str(claims["sub"])
    email = str(claims["email"]).strip().lower()
    identity = db.scalar(select(FederatedIdentity).where(
        FederatedIdentity.issuer == GOOGLE_ISSUER,
        FederatedIdentity.subject == subject,
    ))

    if identity:
        user = db.get(User, identity.user_id)
        if not user or user.account_status != AccountStatus.ACTIVE:
            raise HTTPException(status_code=401, detail="Google account is not available")
        tokens = issue_session(user, db)
        db.commit()
        return tokens

    if payload.flow == "login":
        raise HTTPException(
            status_code=404,
            detail="No Google-linked account was found. Create an account or sign in and connect Google from your profile.",
        )
    if not payload.phone:
        raise HTTPException(status_code=422, detail="A phone number is required to create an account")
    if db.scalar(select(User).where(func.lower(User.email) == email)):
        raise HTTPException(
            status_code=409,
            detail="An account already uses this email. Sign in with that account and connect Google from your profile.",
        )
    if db.scalar(select(User).where(User.phone == payload.phone)):
        raise HTTPException(status_code=409, detail="A user with this phone number already exists")

    full_name = str(claims.get("name") or email.partition("@")[0]).strip()[:120] or "Afubom user"
    user = User(
        full_name=full_name,
        phone=payload.phone,
        email=email,
        password_hash=hash_password(secrets.token_urlsafe(48)),
    )
    db.add(user)
    try:
        db.flush()
        db.add(FederatedIdentity(
            user_id=user.id,
            issuer=GOOGLE_ISSUER,
            subject=subject,
            email=email,
        ))
        tokens = issue_session(user, db)
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="An account already uses these details") from exc
    return tokens


@router.post("/google/link")
def link_google_account(
    payload: GoogleLinkRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Current password is incorrect")

    claims = verify_google_request(payload.credential)
    subject = str(claims["sub"])
    email = str(claims["email"]).strip().lower()
    if not user.email or user.email.strip().lower() != email:
        raise HTTPException(status_code=400, detail="Google email must match the email on this account")

    email_owner = db.scalar(select(User).where(func.lower(User.email) == email, User.id != user.id))
    if email_owner:
        raise HTTPException(status_code=409, detail="This email is already linked to another account")

    existing = db.scalar(select(FederatedIdentity).where(
        FederatedIdentity.issuer == GOOGLE_ISSUER,
        FederatedIdentity.subject == subject,
    ))
    if existing:
        if existing.user_id == user.id:
            return {"message": "Google account is already connected"}
        raise HTTPException(status_code=409, detail="This Google account is already connected elsewhere")

    db.add(FederatedIdentity(
        user_id=user.id,
        issuer=GOOGLE_ISSUER,
        subject=subject,
        email=email,
    ))
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="This Google account is already connected elsewhere") from exc
    return {"message": "Google account connected successfully"}


@router.post("/forgot-password")
def forgot_password(payload: ForgotPasswordRequest, db: Session = Depends(get_db)):
    identifier = payload.identifier.strip()
    user = db.scalar(select(User).where(or_(User.phone == identifier, User.email == identifier)))
    if user and user.email:
        db.execute(
            PasswordResetCode.__table__.update()
            .where(PasswordResetCode.user_id == user.id, PasswordResetCode.used.is_(False))
            .values(used=True)
        )
        code = f"{secrets.randbelow(1000000):06d}"
        db.add(PasswordResetCode(
            user_id=user.id,
            code_hash=hashlib.sha256(code.encode()).hexdigest(),
            expires_at=datetime.now(timezone.utc) + timedelta(minutes=15),
        ))
        db.commit()
        send_reset_code(user.email, code)
    return {"message": "If an account matches, a reset code has been sent."}


@router.post("/reset-password")
def reset_password(payload: ResetPasswordRequest, db: Session = Depends(get_db)):
    identifier = payload.identifier.strip()
    user = db.scalar(select(User).where(or_(User.phone == identifier, User.email == identifier)))
    if not user:
        raise HTTPException(status_code=400, detail="Invalid reset request")
    code_hash = hashlib.sha256(payload.code.encode()).hexdigest()
    reset = db.scalar(select(PasswordResetCode).where(
        PasswordResetCode.user_id == user.id,
        PasswordResetCode.code_hash == code_hash,
        PasswordResetCode.used.is_(False),
    ))
    expires_at = reset.expires_at if reset else None
    if expires_at and expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if not reset or expires_at <= datetime.now(timezone.utc):
        raise HTTPException(status_code=400, detail="Reset code is invalid or expired")
    user.password_hash = hash_password(payload.new_password)
    reset.used = True
    db.commit()
    return {"message": "Password updated successfully. Sign in with your new password."}


@router.post("/refresh", response_model=TokenResponse)
def refresh(payload: RefreshRequest, db: Session = Depends(get_db)):
    try:
        token_payload = decode_token(payload.refresh_token)
    except ValueError as exc:
        raise HTTPException(status_code=401, detail="Invalid or expired refresh token") from exc
    if token_payload.get("type") != "refresh":
        raise HTTPException(status_code=401, detail="Invalid refresh token")
    stored = db.scalar(select(RefreshToken).where(
        RefreshToken.token == payload.refresh_token,
        RefreshToken.revoked.is_(False),
    ))
    if not stored:
        raise HTTPException(status_code=401, detail="Refresh token is revoked or unknown")
    user = db.get(User, token_payload["sub"])
    if not user:
        raise HTTPException(status_code=401, detail="User no longer exists")
    stored.revoked = True
    access = create_access_token(user.id, user.role.value)
    refresh_token = create_refresh_token(user.id)
    settings = get_settings()
    db.add(RefreshToken(
        user_id=user.id,
        token=refresh_token,
        expires_at=datetime.now(timezone.utc) + timedelta(days=settings.refresh_token_days),
    ))
    db.commit()
    return TokenResponse(access_token=access, refresh_token=refresh_token)


@router.post("/logout", status_code=204)
def logout(payload: RefreshRequest, db: Session = Depends(get_db)):
    stored = db.scalar(select(RefreshToken).where(RefreshToken.token == payload.refresh_token))
    if stored:
        stored.revoked = True
        db.commit()
    return None


@router.get("/me", response_model=UserResponse)
def me(user: User = Depends(get_current_user)):
    return user
