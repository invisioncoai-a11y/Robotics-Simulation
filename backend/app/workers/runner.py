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


def recover_orphaned_jobs() -> int:
    db = SessionLocal()
    try:
        recovered = ExperimentService.recover_stale_running_experiments(
            db,
            stale_after_seconds=0 if settings.use_external_worker else 300,
        )
        if recovered:
            logger.warning(f"Recovered {recovered} interrupted running experiment(s) back to queued.")
        return recovered
    except Exception as e:
        logger.error(f"Failed stale-job recovery on worker startup: {e}", exc_info=True)
        return 0
    finally:
        db.close()


def run_worker_loop():
    logger.info("Starting Robotics Lab Experiment Worker...")
    logger.info(f"Poll interval: {settings.worker_poll_interval}s, Concurrency: {settings.worker_concurrency}")
    recover_orphaned_jobs()

    while running:
        db = SessionLocal()
        try:
            exp_id = ExperimentService.claim_next_queued_experiment(db)

            if exp_id is not None:
                logger.info(f"Claimed experiment #{exp_id}")
                ExperimentService.execute_experiment(db, exp_id, already_claimed=True)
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

