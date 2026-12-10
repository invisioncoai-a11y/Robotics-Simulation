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

router = APIRouter(prefix="/experiments", tags=["Experiments"])


def _run_experiment_in_background(experiment_id: int):
    """Fallback executor in background thread if external worker process isn't running."""
    db = SessionLocal()
    try:
        exp = db.query(ExperimentModel).filter(ExperimentModel.id == experiment_id).first()
        if exp and exp.status == "queued":
            ExperimentService.execute_experiment(db, experiment_id)
    finally:
        db.close()


@router.get("", response_model=List[ExperimentResponse])
def get_all_experiments(
    skip: int = Query(0, ge=0),
    limit: int = Query(30, ge=1, le=100),
    db: Session = Depends(get_db),
):
    experiments = (
        db.query(ExperimentModel)
        .order_by(ExperimentModel.created_at.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )
    return experiments


@router.post("", response_model=ExperimentResponse, status_code=status.HTTP_201_CREATED)
def create_experiment(
    exp_in: ExperimentCreate,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    try:
        experiment = ExperimentService.create_experiment(db, exp_in)
        # Enqueue execution via FastAPI background tasks so it runs immediately even without external worker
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


@router.post("/{experiment_id}/cancel")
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
            traces[run.algorithm_identifier] = {
                "algorithm_identifier": run.algorithm_identifier,
                "run_id": run.id,
                "trajectory": run.evaluation_result.sample_trajectory,
                "policy": run.policy,
                "value_table": run.value_table,
                "q_table": run.q_table,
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

    # CSV Format
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        "Algorithm",
        "Category",
        "Success Rate (%)",
        "Average Path Length",
        "Average Cumulative Reward",
        "Collision Rate",
        "Execution Duration (s)",
    ])
    for item in comparison["metrics_table"]:
        writer.writerow([
            item["algorithm_name"],
            item["category"],
            item["success_rate"],
            item["average_path_length"],
            item["average_cumulative_reward"],
            item["collision_rate"],
            item["execution_duration"],
        ])

    csv_data = output.getvalue()
    return Response(
        content=csv_data,
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename=experiment_{experiment_id}_results.csv"},
    )
