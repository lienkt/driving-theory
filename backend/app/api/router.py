"""Collects every /api/v1 router."""

from fastapi import APIRouter

from app.api import content, health, signs, tutor

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(content.router)
api_router.include_router(signs.router)
api_router.include_router(tutor.router)
