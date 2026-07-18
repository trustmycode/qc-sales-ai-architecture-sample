from __future__ import annotations

import re
from uuid import uuid4

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import RequestResponseEndpoint
from starlette.middleware.trustedhost import TrustedHostMiddleware
from starlette.responses import Response

from app.api.routes import router
from app.config import Settings
from app.container import AppContainer
from app.db.session import create_session_factory
from app.integrations.fakes import (
    FakeCRMClient,
    FakeLLMClient,
    FakeNotificationClient,
    FakeOAuthTokenProvider,
)
from app.observability.context import trace_id_var
from app.observability.logging import configure_logging

_TRACE_PATTERN = re.compile(r"^[A-Za-z0-9_-]{1,64}$")
_MAX_BODY_BYTES = 64 * 1024


def default_container() -> AppContainer:
    settings = Settings.from_environment()
    return AppContainer(
        session_factory=create_session_factory(settings.database_url),
        crm=FakeCRMClient(),
        llm=FakeLLMClient(),
        notifications=FakeNotificationClient(),
        oauth=FakeOAuthTokenProvider(),
        settings=settings,
    )


def create_app(container: AppContainer | None = None) -> FastAPI:
    configure_logging()
    app = FastAPI(
        title="CRM Quality Review — Architecture Sample",
        debug=False,
    )
    app.state.container = container or default_container()
    app.add_middleware(
        TrustedHostMiddleware,
        allowed_hosts=["localhost", "127.0.0.1", "testserver", "api"],
    )

    @app.middleware("http")
    async def request_context(request: Request, call_next: RequestResponseEndpoint) -> Response:
        content_length = request.headers.get("content-length")
        if content_length:
            try:
                request_size = int(content_length)
            except ValueError:
                return JSONResponse(status_code=400, content={"detail": "Invalid content length"})
            if request_size > _MAX_BODY_BYTES:
                return JSONResponse(status_code=413, content={"detail": "Request too large"})
        candidate = request.headers.get("X-Trace-Id", "")
        trace_id = candidate if _TRACE_PATTERN.fullmatch(candidate) else uuid4().hex
        token = trace_id_var.set(trace_id)
        try:
            response = await call_next(request)
            response.headers["X-Trace-Id"] = trace_id
            return response
        finally:
            trace_id_var.reset(token)

    app.include_router(router)
    return app


app = create_app()
