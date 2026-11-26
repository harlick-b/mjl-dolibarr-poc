from fastapi import APIRouter

from app.webapi.partners import router as partners_router
from app.webapi.task_categories import router as task_categories_router

router = APIRouter()
router.include_router(partners_router)
router.include_router(task_categories_router)
