from typing import Optional

from pydantic import BaseModel, Field


class UserCreate(BaseModel):
    email: str
    password: str
    name: Optional[str] = None


class UserLogin(BaseModel):
    email: str
    password: str


class ProfileUpdate(BaseModel):
    preferences: Optional[dict] = Field(default=None)
    models_config: Optional[dict] = Field(default=None)
    api_keys: Optional[dict] = Field(default=None)
