import time
import logging
import signal
import sys
from app.persistence.database import SessionLocal
from app.persistence.models import ExperimentModel
from app.services.experiment_service import ExperimentService
from app.configuration import settings

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger("worker")

running = True


def signal_handler(sig, frame):
    global running
    logger.info("Worker received shutdown signal. Terminating gracefully...")
    running = False


signal.signal(signal.SIGINT, signal_handler)
signal.signal(signal.SIGTERM, signal_handler)


def run_worker_loop():
    logger.info("Starting Robotics Lab Experiment Worker...")
    logger.info(f"Poll interval: {settings.worker_poll_interval}s, Concurrency: {settings.worker_concurrency}")

    while running:
        db = SessionLocal()
        try:
            # Find next queued experiment
            experiment = (
                db.query(ExperimentModel)
                .filter(ExperimentModel.status == "queued")
                .order_by(ExperimentModel.created_at.asc())
                .first()
            )

            if experiment:
                exp_id = experiment.id
                logger.info(f"Claimed experiment #{exp_id} ('{experiment.name}')")
                ExperimentService.execute_experiment(db, exp_id)
                logger.info(f"Finished experiment #{exp_id}")
            else:
                time.sleep(settings.worker_poll_interval)
        except Exception as e:
            logger.error(f"Worker loop error: {e}", exc_info=True)
            time.sleep(settings.worker_poll_interval)
        finally:
            db.close()


if __name__ == "__main__":
    run_worker_loop()

