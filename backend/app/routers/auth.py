from __future__ import annotations
import uuid
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel, EmailStr, ConfigDict, Field
import os
import sys
from slowapi import Limiter
from slowapi.util import get_remote_address

from app.database import get_db
from app.auth import hash_password, verify_password, create_access_token, get_current_user, require_role
from app.models.user import User, ROLES

router = APIRouter(prefix="/auth", tags=["auth"])

# Local limiter handle. Decorators applied below are evaluated against the
# `request.app.state.limiter` set in main.py at startup. Disabled in pytest runs.
_TESTING = "pytest" in sys.modules or os.environ.get("TESTING") == "1"
_limiter = Limiter(key_func=get_remote_address, enabled=not _TESTING)


# Default role for self-registration. Admin/analyst roles are granted only by an existing admin
# via PATCH /api/v1/auth/users/{id}/role. This closes a P0 privilege-escalation hole that
# previously allowed any anonymous caller to POST `role="admin"` and be granted it.
SELF_REGISTRATION_ROLE = "journalist"


class UserRegister(BaseModel):
    """Self-registration payload. Extra fields (notably `role`) are silently
    ignored so an attacker cannot self-elevate by adding `"role": "admin"`."""
    model_config = ConfigDict(extra="ignore")
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)
    full_name: str = Field(..., min_length=1, max_length=255)


class UserResponse(BaseModel):
    id: uuid.UUID
    email: str
    full_name: str
    role: str
    is_active: bool

    model_config = ConfigDict(from_attributes=True)


class RoleUpdate(BaseModel):
    role: str = Field(..., description=f"One of: {', '.join(ROLES)}")


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


@router.post("/register", response_model=UserResponse, status_code=201)
@_limiter.limit("5/minute")
async def register(request: Request, user_data: UserRegister, db: AsyncSession = Depends(get_db)) -> UserResponse:
    """Public self-registration. Always creates an account with the lowest role
    ('journalist'). Privilege elevation requires an admin to call PATCH /users/{id}/role."""
    result = await db.execute(select(User).where(User.email == user_data.email))
    if result.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Email already registered")

    user = User(
        email=user_data.email,
        hashed_password=hash_password(user_data.password),
        full_name=user_data.full_name,
        role=SELF_REGISTRATION_ROLE,
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return UserResponse.model_validate(user)


@router.post("/login", response_model=TokenResponse)
@_limiter.limit("10/minute")
async def login(
    request: Request,
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: AsyncSession = Depends(get_db),
) -> TokenResponse:
    """Login and get JWT token. Rate-limited (5/minute/IP) at the middleware layer."""
    result = await db.execute(select(User).where(User.email == form_data.username))
    user = result.scalar_one_or_none()

    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    if not user.is_active:
        raise HTTPException(status_code=403, detail="Account disabled")

    token = create_access_token(str(user.id))
    return TokenResponse(access_token=token)


@router.get("/me", response_model=UserResponse)
async def get_me(current_user: User = Depends(get_current_user)) -> UserResponse:
    """Get current user info."""
    return UserResponse.model_validate(current_user)


@router.patch("/users/{user_id}/role", response_model=UserResponse)
async def update_user_role(
    user_id: uuid.UUID,
    payload: RoleUpdate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_role("admin")),
) -> UserResponse:
    """Admin-only: change a user's role."""
    if payload.role not in ROLES:
        raise HTTPException(status_code=400, detail=f"Role must be one of: {', '.join(ROLES)}")
    res = await db.execute(select(User).where(User.id == user_id))
    user = res.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    user.role = payload.role
    await db.commit()
    await db.refresh(user)
    return UserResponse.model_validate(user)
