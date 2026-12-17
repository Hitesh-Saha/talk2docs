from typing import Optional

from pydantic import BaseModel


class SessionCreate(BaseModel):
    title: Optional[str] = "New Session"


class SessionUpdate(BaseModel):
    title: Optional[str] = None
    archived: Optional[bool] = None
