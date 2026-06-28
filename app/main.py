import os
import redis.asyncio as redis
from dotenv import load_dotenv
from fastapi import FastAPI
from starlette.middleware.sessions import SessionMiddleware
from fastapi_limiter import FastAPILimiter

from app.api.router import api_router


def create_app() -> FastAPI:
    load_dotenv()

    app = FastAPI()
    app.add_middleware(
        SessionMiddleware,
        secret_key=os.getenv("SECRET_KEY", "change-me-in-production"),
    )
    app.include_router(api_router)

    @app.on_event("startup")
    async def startup():
        redis_url = os.getenv("REDIS_URL", "redis://localhost:6379/0")
        redis_client = redis.from_url(
            redis_url,
            encoding="utf-8",
            decode_responses=True,
        )
        await FastAPILimiter.init(redis_client)

    @app.get("/")
    def root():
        return {"message": "Hello World"}

    return app


app = create_app()
