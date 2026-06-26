from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.database.session import init_db
from app.routes import dashboard, auth_routes
from app.scheduler.jobs import daily_post_job


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()

    from apscheduler.schedulers.asyncio import AsyncIOScheduler
    scheduler = AsyncIOScheduler()

    hour, minute = settings.default_post_time.split(":")
    scheduler.add_job(
        daily_post_job,
        "cron",
        hour=int(hour),
        minute=int(minute),
        id="daily_gbp_post",
        replace_existing=True,
    )
    scheduler.start()
    app.state.scheduler = scheduler

    yield
    scheduler.shutdown()


app = FastAPI(title="GBP Auto Poster", version="1.0.0", lifespan=lifespan)

app.mount("/static", StaticFiles(directory="static"), name="static")

app.include_router(dashboard.router)
app.include_router(auth_routes.router)
