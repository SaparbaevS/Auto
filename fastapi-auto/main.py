from contextlib import asynccontextmanager

from fastapi import FastAPI

import models  # noqa: F401
from api.admin import router as admin_router
from api.auth import router as auth_router
from api.users import router as users_router
from core.database import AsyncSessionLocal, engine
from models.base import Base
from services.init_service import seed_initial_data


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    async with AsyncSessionLocal() as db:
        await seed_initial_data(db)
    yield


app = FastAPI(title="Auto API", version="1.0.0", lifespan=lifespan)

app.include_router(auth_router)
app.include_router(users_router)
app.include_router(admin_router)
