import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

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
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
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
        "documentation": "/docs",
        "api_v1": "/api/v1",
    }

