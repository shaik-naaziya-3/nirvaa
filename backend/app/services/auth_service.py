from __future__ import annotations

import uuid
from typing import Optional

import jwt
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import AuthenticationError, ConflictError, NotFoundError
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.models.emergency_contact import EmergencyContact
from app.models.privacy_preference import PrivacyPreference
from app.models.user import User
from app.schemas.auth import (
    LoginRequest,
    RegisterRequest,
    TokenResponse,
    UserProfileUpdate,
    UserResponse,
)


def register_user(db: Session, payload: RegisterRequest) -> TokenResponse:
    email_norm = payload.email.lower().strip()
    existing = db.scalar(select(User).where(User.email == email_norm))
    if existing:
        raise ConflictError("An account with this email already exists")

    user = User(
        email=email_norm,
        full_name=payload.full_name.strip(),
        phone_number=payload.phone_number.strip() if payload.phone_number else None,
        password_hash=hash_password(payload.password),
        role=payload.role,
        home_city=payload.home_city.strip() if payload.home_city else None,
    )
    db.add(user)
    db.flush()

    # Create default privacy preferences for every user
    prefs = PrivacyPreference(user_id=user.id)
    db.add(prefs)

    # Link any pending trusted-contact invitations addressed to this email
    pending_invites = db.scalars(
        select(EmergencyContact).where(
            EmergencyContact.contact_email == email_norm,
            EmergencyContact.contact_user_id.is_(None),
        )
    ).all()
    for invite in pending_invites:
        invite.contact_user_id = user.id

    db.commit()
    db.refresh(user)
    return _build_token_response(user)


def authenticate_user(db: Session, payload: LoginRequest) -> TokenResponse:
    email_norm = payload.email.lower().strip()
    user = db.scalar(select(User).where(User.email == email_norm))
    if not user or not verify_password(payload.password, user.password_hash):
        raise AuthenticationError("Invalid email or password")
    if not user.is_active:
        raise AuthenticationError("Account is deactivated")
    return _build_token_response(user)


def refresh_user_token(db: Session, refresh_token: str) -> TokenResponse:
    try:
        claims = decode_token(refresh_token, expected_type="refresh")
        user_id = uuid.UUID(str(claims["sub"]))
    except (jwt.PyJWTError, ValueError) as exc:
        raise AuthenticationError("Invalid or expired refresh token") from exc

    user = db.get(User, user_id)
    if not user or not user.is_active:
        raise AuthenticationError("User not found or inactive")
    return _build_token_response(user)


def get_user_by_id(db: Session, user_id: uuid.UUID) -> User:
    user = db.get(User, user_id)
    if not user:
        raise NotFoundError("User not found")
    return user


def update_user_profile(
    db: Session, user: User, payload: UserProfileUpdate
) -> User:
    if payload.full_name is not None:
        user.full_name = payload.full_name.strip()
    if payload.phone_number is not None:
        user.phone_number = payload.phone_number.strip() or None
    if payload.home_city is not None:
        user.home_city = payload.home_city.strip() or None
    if payload.role is not None:
        user.role = payload.role
    db.commit()
    db.refresh(user)
    return user


def _build_token_response(user: User) -> TokenResponse:
    settings = get_settings()
    access = create_access_token(subject=str(user.id), role=user.role)
    refresh = create_refresh_token(subject=str(user.id), role=user.role)
    return TokenResponse(
        access_token=access,
        refresh_token=refresh,
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        user=UserResponse.model_validate(user),
    )
