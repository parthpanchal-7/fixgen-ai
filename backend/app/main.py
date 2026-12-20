import asyncio
import time
import traceback
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse
from app.config import settings
from app.db.chroma import cleanup_expired_sessions, warmup_chroma
from app.db.sqlite import init_db
from app.api.routes import health, diagnose, local, manuals


@asynccontextmanager
async def lifespan(app: FastAPI):
    for d in (
        settings.chroma_dir,
        settings.manuals_dir,
        settings.bills_dir,
        settings.temp_sessions_dir,
    ):
        d.mkdir(parents=True, exist_ok=True)
    init_db()
    cleanup_expired_sessions()
    asyncio.create_task(asyncio.to_thread(warmup_chroma))
    yield


app = FastAPI(
    title="FixGen AI API",
    version="0.1.0",
    description="Generation-aware industrial repair intelligence backend.",
    lifespan=lifespan,
)

app.add_middleware(GZipMiddleware, minimum_size=500)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["X-Process-Time-Ms"],
    max_age=600,
)


@app.middleware("http")
async def add_process_time_header(request: Request, call_next):
    start = time.perf_counter()
    response = await call_next(request)
    elapsed_ms = (time.perf_counter() - start) * 1000.0
    response.headers["X-Process-Time-Ms"] = f"{elapsed_ms:.2f}"
    return response


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    traceback.print_exc()
    headers = {}
    origin = request.headers.get("origin")
    if origin and (origin in settings.cors_origin_list or "*" in settings.cors_origin_list):
        headers["Access-Control-Allow-Origin"] = origin
        headers["Access-Control-Allow-Credentials"] = "true"
        headers["Vary"] = "Origin"
    return JSONResponse(
        status_code=500,
        content={"detail": str(exc)},
        headers=headers,
    )

app.include_router(health.router)
app.include_router(diagnose.router)
app.include_router(local.router)
app.include_router(manuals.router)
