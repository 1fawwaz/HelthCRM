from fastapi import APIRouter

from app.api.chat import router as chat_router
from app.api.followups import router as followups_router
from app.api.hcps import router as hcps_router
from app.api.interactions import router as interactions_router

api_router = APIRouter()
api_router.include_router(chat_router)
api_router.include_router(interactions_router)
api_router.include_router(hcps_router)
api_router.include_router(followups_router)

__all__ = ["api_router"]
