import uuid

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import create_jwt_token, get_current_user, hash_password, verify_password
from app.db.database import get_db
from app.models.orm import Profile, User
from app.schemas.auth import ProfileUpdate, UserCreate, UserLogin
from app.services.llm.catalog import (
    EMBEDDING_CATALOG,
    PROVIDER_CATALOG,
    canonical_provider,
    default_models_config,
    normalize_api_keys,
    normalize_models_config,
)

auth_router = APIRouter()


def _set_auth_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        key="access_token",
        value=token,
        httponly=True,
        samesite="lax",
        secure=False,  # Set to True in production (HTTPS)
        max_age=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )


def _get_or_create_profile(user: User, db: Session) -> Profile:
    if not user.profile:
        profile = Profile(
            id=str(uuid.uuid4()),
            user_id=user.id,
            preferences={},
            models_config=default_models_config(),
            api_keys={},
        )
        db.add(profile)
        db.commit()
        db.refresh(user)
    return user.profile


def _serialize_profile(profile: Profile) -> dict:
    return {
        "id": profile.id,
        "preferences": profile.preferences or {},
        "models_config": normalize_models_config(profile.models_config),
        "api_keys": normalize_api_keys(profile.api_keys),
    }


@auth_router.post("/auth/register")
async def register(user_data: UserCreate, response: Response, db: Session = Depends(get_db)):
    if db.query(User).filter(User.email == user_data.email).first():
        raise HTTPException(status_code=400, detail="Email already registered")

    user_id = str(uuid.uuid4())
    user = User(
        id=user_id,
        email=user_data.email,
        name=user_data.name,
        password_hash=hash_password(user_data.password),
    )
    db.add(user)

    profile = Profile(
        id=str(uuid.uuid4()),
        user_id=user_id,
        preferences={},
        models_config=default_models_config(),
        api_keys={},
    )
    db.add(profile)
    db.commit()
    db.refresh(user)

    token = create_jwt_token(user.id, user.email)
    _set_auth_cookie(response, token)

    return {"user": {"id": user.id, "email": user.email, "name": user.name}}


@auth_router.post("/auth/login")
async def login(credentials: UserLogin, response: Response, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == credentials.email).first()
    if not user:
        raise HTTPException(status_code=404, detail="No account found with this email. Please sign up.")
    if not verify_password(credentials.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Incorrect password")

    _get_or_create_profile(user, db)
    token = create_jwt_token(user.id, user.email)
    _set_auth_cookie(response, token)

    return {"user": {"id": user.id, "email": user.email, "name": user.name}}


@auth_router.post("/auth/logout")
async def logout(response: Response):
    response.delete_cookie(key="access_token")
    return {"message": "Logged out successfully"}


@auth_router.get("/auth/providers")
async def get_providers():
    """Return supported LLM chat providers and their available models."""
    return list(PROVIDER_CATALOG.values())


@auth_router.get("/auth/embedding-providers")
async def get_embedding_providers():
    """Return supported embedding providers and their available models."""
    return list(EMBEDDING_CATALOG.values())


@auth_router.get("/auth/me")
async def get_user_profile(
    user_id: str = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    profile = _get_or_create_profile(user, db)
    return {
        "id": user.id,
        "email": user.email,
        "name": user.name,
        "profile": _serialize_profile(profile),
    }


@auth_router.put("/auth/profile")
async def update_profile(
    data: ProfileUpdate,
    user_id: str = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    profile = _get_or_create_profile(user, db)

    if data.preferences is not None:
        profile.preferences = data.preferences
    if data.models_config is not None:
        current_models = dict(profile.models_config or {})
        current_models.update(data.models_config)
        profile.models_config = normalize_models_config(current_models)
    if data.api_keys is not None:
        current_keys = normalize_api_keys(profile.api_keys)
        for key, value in data.api_keys.items():
            provider = canonical_provider(key)
            if isinstance(value, str) and value.strip():
                current_keys[provider] = value.strip()
            else:
                current_keys.pop(provider, None)
        profile.api_keys = current_keys

    db.commit()
    db.refresh(profile)

    return {"user_id": profile.user_id, **_serialize_profile(profile)}


@auth_router.delete("/auth/me")
async def delete_account(
    response: Response,
    user_id: str = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    try:
        db.delete(user)
        db.commit()
        response.delete_cookie(key="access_token")
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Failed to delete account: {exc}") from exc

    return {"message": "Account deleted successfully"}
