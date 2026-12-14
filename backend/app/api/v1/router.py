from fastapi import APIRouter

from app.api.v1 import assistance, auth, contacts, emergencies, offline, privacy, sessions

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(contacts.router)
api_router.include_router(privacy.router)
api_router.include_router(sessions.router)
api_router.include_router(emergencies.router)
api_router.include_router(offline.router)
api_router.include_router(assistance.router)
