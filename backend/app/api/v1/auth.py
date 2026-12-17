from datetime import datetime, timedelta, timezone
import hashlib
import secrets

import httpx

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import or_, select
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
from backend.app.models import PasswordResetCode, RefreshToken, User
from backend.app.schemas import (
    ForgotPasswordRequest,
    LoginRequest,
    RefreshRequest,
    RegisterRequest,
    ResetPasswordRequest,
    TokenResponse,
    UserResponse,
)


router = APIRouter(prefix="/auth", tags=["Authentication"])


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
    settings = get_settings()
    access = create_access_token(user.id, user.role.value)
    refresh = create_refresh_token(user.id)
    db.add(RefreshToken(
        user_id=user.id,
        token=refresh,
        expires_at=datetime.now(timezone.utc) + timedelta(days=settings.refresh_token_days),
    ))
    db.commit()
    return TokenResponse(access_token=access, refresh_token=refresh)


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
