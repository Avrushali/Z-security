from fastapi import APIRouter, Depends, HTTPException, Request, status
from slowapi import Limiter
from slowapi.util import get_remote_address
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    get_current_user,
    get_db,
    get_user_role_codes,
    verify_password,
)
from app.models import AuditLog, User
from app.schemas.auth import LoginRequest, RefreshRequest, TokenResponse, UserProfileResponse

router = APIRouter(prefix="/auth", tags=["Authentication"])
limiter = Limiter(key_func=get_remote_address)


@router.post("/login", response_model=TokenResponse)
@limiter.limit(settings.LOGIN_RATE_LIMIT)
def login(request: Request, payload: LoginRequest, db: Session = Depends(get_db)):
    email_normalized = payload.email.strip().lower()
    user = db.query(User).filter(User.email == email_normalized).first()

    if not user or not verify_password(payload.password, user.password_hash):
        db.add(
            AuditLog(
                actor_user_id=user.id if user else None,
                action="LOGIN_FAILED",
                entity_type="USER",
                entity_id=str(user.id) if user else email_normalized,
                details_json={"email": email_normalized},
            )
        )
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is disabled",
        )

    roles = get_user_role_codes(db, user.id)
    access_token = create_access_token(user.id, roles)
    refresh_token = create_refresh_token(user.id, roles)

    db.add(
        AuditLog(
            actor_user_id=user.id,
            action="LOGIN_SUCCESS",
            entity_type="USER",
            entity_id=str(user.id),
            details_json={"roles": roles},
        )
    )
    db.commit()

    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_in_seconds=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        user=UserProfileResponse(
            id=user.id,
            full_name=user.full_name,
            email=user.email,
            is_active=user.is_active,
            roles=roles,
        ),
    )


@router.post("/refresh", response_model=TokenResponse)
def refresh_access_token(payload: RefreshRequest, db: Session = Depends(get_db)):
    decoded = decode_token(payload.refresh_token, expected_type="refresh")
    try:
        user_id = int(decoded["sub"])
    except (ValueError, TypeError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token subject",
        )

    user = db.query(User).filter(User.id == user_id, User.is_active.is_(True)).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or inactive",
        )

    roles = get_user_role_codes(db, user.id)
    new_access_token = create_access_token(user.id, roles)
    new_refresh_token = create_refresh_token(user.id, roles)

    return TokenResponse(
        access_token=new_access_token,
        refresh_token=new_refresh_token,
        expires_in_seconds=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        user=UserProfileResponse(
            id=user.id,
            full_name=user.full_name,
            email=user.email,
            is_active=user.is_active,
            roles=roles,
        ),
    )


@router.get("/me", response_model=UserProfileResponse)
def read_current_user(current: tuple[User, list[str]] = Depends(get_current_user)):
    user, roles = current
    return UserProfileResponse(
        id=user.id,
        full_name=user.full_name,
        email=user.email,
        is_active=user.is_active,
        roles=roles,
    )
