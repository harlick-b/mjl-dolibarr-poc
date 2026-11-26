from fastapi import APIRouter

from app.webapi.partners import router as partners_router

router = APIRouter()
router.include_router(partners_router)
