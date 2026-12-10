#!/bin/sh
set -e

echo "Running database migrations..."
alembic upgrade head || python -c "from app.persistence.database import Base, engine; import app.persistence.models; Base.metadata.create_all(bind=engine)"

echo "Starting application..."
exec "$@"

