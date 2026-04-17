from fastapi import APIRouter

from src.assistants.router import router as assistants_router
from src.auth.router import router as auth_router
from src.chat.router import router as chat_router
from src.llm.router import router as llm_router
from src.users.router import router as users_router

api_v1_router = APIRouter(prefix="/api/v1")

api_v1_router.include_router(auth_router)
api_v1_router.include_router(users_router)
api_v1_router.include_router(chat_router)
api_v1_router.include_router(llm_router)
api_v1_router.include_router(assistants_router)
