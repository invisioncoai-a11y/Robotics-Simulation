import io
import csv
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks, Query, Response, status
from sqlalchemy.orm import Session

from app.persistence.database import get_db, SessionLocal
from app.persistence.models import ExperimentModel, AlgorithmRunModel
from app.schemas.experiment import (
    ExperimentCreate,
    ExperimentResponse,
    ComparisonResponse,
)
from app.services.experiment_service import ExperimentService
from app.configuration import settings
from app.core.security import require_write_access

router = APIRouter(prefix="/experiments", tags=["Experiments"])


def _run_experiment_in_background(experiment_id: int):
    """Fallback executor in background thread if external worker process hasn't claimed the job."""
    db = SessionLocal()
    try:
        if ExperimentService.claim_experiment(db, experiment_id):
            ExperimentService.execute_experiment(db, experiment_id, already_claimed=True)
    finally:
        db.close()


@router.get("/stats")
def get_experiment_stats(db: Session = Depends(get_db)):
    total = db.query(ExperimentModel).count()
    completed = db.query(ExperimentModel).filter(ExperimentModel.status == "completed").count()
    running = db.query(ExperimentModel).filter(ExperimentModel.status == "running").count()
    queued = db.query(ExperimentModel).filter(ExperimentModel.status == "queued").count()
    failed = db.query(ExperimentModel).filter(ExperimentModel.status == "failed").count()
    cancelled = db.query(ExperimentModel).filter(ExperimentModel.status == "cancelled").count()
    return {
        "total": total,
        "completed": completed,
        "running": running,
        "queued": queued,
        "failed": failed,
        "cancelled": cancelled,
    }


@router.get("", response_model=List[ExperimentResponse])
def get_all_experiments(
    response: Response,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=500),
    status_filter: Optional[str] = Query(None, alias="status"),
    db: Session = Depends(get_db),
):
    query = db.query(ExperimentModel)
    if status_filter:
        query = query.filter(ExperimentModel.status == status_filter)
    total = query.count()
    response.headers["X-Total-Count"] = str(total)
    experiments = (
        query
        .order_by(ExperimentModel.created_at.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )
    return experiments


@router.post(
    "",
    response_model=ExperimentResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_write_access)],
)
def create_experiment(
    exp_in: ExperimentCreate,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    active_count = (
        db.query(ExperimentModel)
        .filter(ExperimentModel.status.in_(["queued", "running"]))
        .count()
    )
    if active_count >= settings.max_active_experiments:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=(
                f"Maximum active experiment capacity ({settings.max_active_experiments}) reached. "
                "Wait for queued or running experiments to finish."
            ),
        )
    try:
        experiment = ExperimentService.create_experiment(db, exp_in)
        # Single-ownership control: let the dedicated worker execute when enabled,
        # otherwise fall back to FastAPI background tasks in single-process dev mode.
        if not settings.use_external_worker:
            background_tasks.add_task(_run_experiment_in_background, experiment.id)
        return experiment
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.get("/{experiment_id}", response_model=ExperimentResponse)
def get_experiment(experiment_id: int, db: Session = Depends(get_db)):
    experiment = (
        db.query(ExperimentModel)
        .filter(ExperimentModel.id == experiment_id)
        .first()
    )
    if not experiment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Experiment #{experiment_id} not found",
        )
    return experiment


@router.post("/{experiment_id}/cancel", dependencies=[Depends(require_write_access)])
def cancel_experiment(experiment_id: int, db: Session = Depends(get_db)):
    exp = db.query(ExperimentModel).filter(ExperimentModel.id == experiment_id).first()
    if not exp:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Experiment #{experiment_id} not found",
        )
    if exp.status in ["completed", "failed"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Experiment is already {exp.status}",
        )
    exp.status = "cancelled"
    db.commit()
    return {"message": f"Experiment #{experiment_id} marked as cancelled"}


@router.get("/{experiment_id}/results", response_model=ComparisonResponse)
def get_experiment_results(experiment_id: int, db: Session = Depends(get_db)):
    try:
        comparison = ExperimentService.get_comparison(db, experiment_id)
        return comparison
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


@router.get("/{experiment_id}/traces")
def get_experiment_traces(experiment_id: int, db: Session = Depends(get_db)):
    exp = db.query(ExperimentModel).filter(ExperimentModel.id == experiment_id).first()
    if not exp:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Experiment #{experiment_id} not found",
        )

    traces = {}
    for run in exp.runs:
        if run.evaluation_result and run.evaluation_result.sample_trajectory:
            rep_seed = (
                run.evaluation_result.result_statistics.get("representative_seed")
                if run.evaluation_result.result_statistics
                else None
            )
            traces[str(run.id)] = {
                "algorithm_identifier": run.algorithm_identifier,
                "run_id": run.id,
                "representative_seed": rep_seed,
                "trajectory": run.evaluation_result.sample_trajectory,
                "policy": run.policy,
                "value_table": run.value_table,
                "q_table": run.q_table,
                "seed_artifacts": run.seed_artifacts,
            }
    return traces


@router.get("/{experiment_id}/export")
def export_experiment(
    experiment_id: int,
    format: str = Query("json", pattern="^(json|csv)$"),
    db: Session = Depends(get_db),
):
    try:
        comparison = ExperimentService.get_comparison(db, experiment_id)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))

    if format == "json":
        return comparison

    # CSV Format (collision_rate is stored in percentage [0..100])
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        "Algorithm",
        "Category",
        "Success Rate (%)",
        "Average Path Length",
        "Average Cumulative Reward",
        "Collision Rate (%)",
        "Execution Duration (s)",
        "Random Seeds",
    ])
    seeds_str = ",".join(str(s) for s in comparison.get("random_seeds", []))
    for item in comparison["metrics_table"]:
        writer.writerow([
            item["algorithm_name"],
            item["category"],
            item["success_rate"],
            item["average_path_length"],
            item["average_cumulative_reward"],
            item["collision_rate"],
            item["execution_duration"],
            seeds_str,
        ])

    csv_data = output.getvalue()
    return Response(
        content=csv_data,
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename=experiment_{experiment_id}_results.csv"},
    )
