import os

import redis.asyncio as redis
from dotenv import load_dotenv
from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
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

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        errors: list[dict] = []
        for error in exc.errors():
            # loc is a tuple like ("body", "password") — drop the "body" prefix
            loc = error.get("loc", ())
            field = ".".join(str(part) for part in loc if part != "body") or "request"
            msg = error.get("msg", "Invalid value.")

            # Pydantic v2 prefixes messages with "Value error, " — strip it
            if msg.startswith("Value error, "):
                msg = msg[len("Value error, "):]

            errors.append({"field": field, "message": msg})

        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content={
                "status": "error",
                "message": "Validation failed. Please fix the errors below.",
                "errors": errors,
            },
        )

    # Redis / rate-limiter startup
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
