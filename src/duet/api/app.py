"""FastAPI application factory and dependency wiring."""

from __future__ import annotations

from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI

from duet.api.deps import init_dependencies
from duet.api.routes import conversations, dates, matches, users


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    init_dependencies()
    yield


def create_app() -> FastAPI:
    app = FastAPI(
        title="Duet Matchmaker",
        description="AI-powered conversational matchmaking agent",
        version="0.1.0",
        lifespan=lifespan,
    )
    app.include_router(users.router, prefix="/api/users", tags=["Users"])
    app.include_router(conversations.router, prefix="/api/conversations", tags=["Conversations"])
    app.include_router(matches.router, prefix="/api/matches", tags=["Matches"])
    app.include_router(dates.router, prefix="/api/dates", tags=["Dates"])

    @app.get("/health")
    async def health():
        return {"status": "ok", "service": "duet-matchmaker"}

    return app
