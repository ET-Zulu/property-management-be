import os
from dotenv import load_dotenv

from fastapi import FastAPI
from starlette.middleware.sessions import SessionMiddleware

from app.api.router import api_router


def create_app() -> FastAPI:
    load_dotenv()

    app = FastAPI()
    app.add_middleware(
        SessionMiddleware,
        secret_key=os.getenv("SECRET_KEY", "change-me-in-production"),
    )
    app.include_router(api_router)

    @app.get("/")
    def root():
        return {"message": "Hello World"}

    return app


app = create_app()
