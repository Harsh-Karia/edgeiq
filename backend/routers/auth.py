"""Authentication routes — signup, login."""

from datetime import datetime, timedelta, timezone
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException
from jose import JWTError, jwt
from passlib.context import CryptContext
from pydantic import BaseModel, EmailStr
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from config import get_settings
from database import User, get_db

router = APIRouter(prefix="/auth", tags=["auth"])
settings = get_settings()
pwd = CryptContext(schemes=["bcrypt"], deprecated="auto")


# ── Schemas ─────────────────────────────────────────────────────────


class SignupRequest(BaseModel):
    email: EmailStr
    password: str


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


# ── Helpers ─────────────────────────────────────────────────────────


def _create_token(user_id: str) -> str:
    expire = datetime.now(timezone.utc) + timedelta(minutes=settings.jwt_expire_minutes)
    return jwt.encode(
        {"sub": user_id, "exp": expire},
        settings.jwt_secret,
        algorithm=settings.jwt_algorithm,
    )


# ── Routes ──────────────────────────────────────────────────────────


@router.post("/signup", response_model=TokenResponse)
async def signup(body: SignupRequest, db: AsyncSession = Depends(get_db)):
    # Check if email exists
    existing = await db.execute(select(User).where(User.email == body.email))
    if existing.scalar_one_or_none():
        raise HTTPException(400, "Email already registered")

    user = User(
        id=uuid4(),
        email=body.email,
        password_hash=pwd.hash(body.password),
    )
    db.add(user)
    await db.commit()

    return TokenResponse(access_token=_create_token(str(user.id)))


@router.post("/login", response_model=TokenResponse)
async def login(body: LoginRequest, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.email == body.email))
    user = result.scalar_one_or_none()

    if not user or not pwd.verify(body.password, user.password_hash):
        raise HTTPException(401, "Invalid credentials")

    return TokenResponse(access_token=_create_token(str(user.id)))


@router.get("/kalshi/status")
async def kalshi_status():
    """Check if Kalshi API key is configured and working."""
    from kalshi.client import kalshi_client
    try:
        balance = await kalshi_client.get_balance()
        return {"connected": True, "balance_cents": balance.get("balance")}
    except Exception as e:
        return {"connected": False, "error": str(e)}
