from fastapi import APIRouter

from app.api.auth import auth_router
from app.api.documents import document_router
from app.api.sessions import session_router

api_router = APIRouter()
api_router.include_router(session_router)
api_router.include_router(document_router)
api_router.include_router(auth_router)

__all__ = ["api_router"]
