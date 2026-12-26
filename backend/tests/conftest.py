import os
import sys
import tempfile
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Ensure backend root is on sys.path
BACKEND_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

from app.persistence.database import Base, get_db
import app.persistence.models  # noqa: F401
from app.main import app


@pytest.fixture()
def isolated_db(monkeypatch):
    """Provides an isolated temporary SQLite database session factory for tests."""
    cache_dir = os.path.join(BACKEND_DIR, ".pytest_cache")
    os.makedirs(cache_dir, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=cache_dir) as tmpdir:
        db_file = os.path.join(tmpdir, "test_robotics.db")
        engine = create_engine(
            f"sqlite:///{db_file}",
            connect_args={"check_same_thread": False, "timeout": 15},
        )
        TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
        Base.metadata.create_all(bind=engine)

        import app.persistence.database as db_mod
        import app.api.routers.experiments as exp_router
        from app.core.security import write_rate_limiter

        write_rate_limiter.reset()
        monkeypatch.setattr(db_mod, "engine", engine)
        monkeypatch.setattr(db_mod, "SessionLocal", TestingSessionLocal)
        monkeypatch.setattr(exp_router, "SessionLocal", TestingSessionLocal)

        def override_get_db():
            db = TestingSessionLocal()
            try:
                yield db
            finally:
                db.close()

        app.dependency_overrides[get_db] = override_get_db
        yield TestingSessionLocal, engine
        write_rate_limiter.reset()
        app.dependency_overrides.clear()
        engine.dispose()
