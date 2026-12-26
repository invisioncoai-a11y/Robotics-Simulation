import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.configuration import settings
from app.persistence.database import check_database_connection
from app.persistence.seed import seed_default_mazes
from app.api.routers import health, mazes, algorithms, experiments

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("api")


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Initializing Robot Navigation Lab API...")
    if check_database_connection():
        logger.info("Connected to MySQL database successfully.")
        # Ensure relational schema tables exist prior to seeding on fresh database volumes
        try:
            from app.persistence.database import Base, engine
            import app.persistence.models  # noqa
            Base.metadata.create_all(bind=engine)
            logger.info("Database tables verified / created.")
        except Exception as e:
            logger.warning(f"Automatic schema table verification notice: {e}")
        seed_default_mazes()
    else:
        logger.warning("Could not establish connection to MySQL during startup.")
    yield
    logger.info("Shutting down Robot Navigation Lab API...")


app = FastAPI(
    title="Robot Navigation Lab — AI630 Robotics and Planning",
    description="Scientific autonomous robot simulation API demonstrating Markov Decision Processes, Dynamic Programming, and Reinforcement Learning.",
    version="1.0.0",
    docs_url="/docs" if settings.docs_enabled else None,
    redoc_url="/redoc" if settings.docs_enabled else None,
    openapi_url="/openapi.json" if settings.docs_enabled else None,
    lifespan=lifespan,
)


@app.middleware("http")
async def enforce_request_size_limit(request: Request, call_next):
    content_length = request.headers.get("content-length")
    if content_length:
        try:
            if int(content_length) > settings.max_request_bytes:
                return JSONResponse(
                    status_code=status.HTTP_413_CONTENT_TOO_LARGE,
                    content={"detail": f"Request payload exceeds {settings.max_request_bytes} byte limit."},
                )
        except ValueError:
            return JSONResponse(
                status_code=status.HTTP_400_BAD_REQUEST,
                content={"detail": "Invalid Content-Length header."},
            )
    return await call_next(request)


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    logger.exception("Unhandled error on %s %s", request.method, request.url.path, exc_info=exc)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "Internal server error"},
    )


# CORS setup
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.parsed_cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["X-Total-Count"],
)

# Mount API routers under /api/v1
app.include_router(health.router, prefix="/api/v1")
app.include_router(mazes.router, prefix="/api/v1")
app.include_router(algorithms.router, prefix="/api/v1")
app.include_router(experiments.router, prefix="/api/v1")


@app.get("/")
def root():
    return {
        "title": "Robot Navigation Lab API",
        "course": "AI630 Robotics and Planning",
        "documentation": "/docs" if settings.docs_enabled else None,
        "api_v1": "/api/v1",
    }

