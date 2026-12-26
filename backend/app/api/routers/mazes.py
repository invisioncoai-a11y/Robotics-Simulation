import logging
from typing import List
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.persistence.database import get_db
from app.persistence.models import MazeModel
from app.schemas.maze import (
    MazeCreate,
    MazeUpdate,
    MazeResponse,
    MazeValidateRequest,
    MazeValidateResponse,
    MazeGenerateRequest,
)
from app.core.maze_validator import MazeValidator, MazeGenerator
from app.core.security import require_write_access

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/mazes", tags=["Mazes"])


@router.get("", response_model=List[MazeResponse])
def get_all_mazes(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db),
):
    mazes = db.query(MazeModel).order_by(MazeModel.created_at.desc()).offset(skip).limit(limit).all()
    return mazes


@router.post(
    "",
    response_model=MazeResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_write_access)],
)
def create_maze(maze_in: MazeCreate, db: Session = Depends(get_db)):
    val = MazeValidator.validate_maze(
        rows=maze_in.rows,
        columns=maze_in.columns,
        start_position=maze_in.start_position,
        goal_position=maze_in.goal_position,
        obstacles=maze_in.obstacles,
    )
    if not val["is_valid"]:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={"message": "Invalid maze configuration", "errors": val["errors"]},
        )

    db_maze = MazeModel(
        name=maze_in.name,
        description=maze_in.description,
        rows=maze_in.rows,
        columns=maze_in.columns,
        start_position=maze_in.start_position,
        goal_position=maze_in.goal_position,
        obstacles=maze_in.obstacles,
        movement_dynamics=maze_in.movement_dynamics.model_dump(),
        rewards=maze_in.rewards.model_dump(),
    )
    try:
        db.add(db_maze)
        db.commit()
        db.refresh(db_maze)
        return db_maze
    except SQLAlchemyError:
        db.rollback()
        logger.exception("Failed to create maze")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Database persistence error while creating maze.",
        )


@router.get("/{maze_id}", response_model=MazeResponse)
def get_maze(maze_id: int, db: Session = Depends(get_db)):
    maze = db.query(MazeModel).filter(MazeModel.id == maze_id).first()
    if not maze:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Maze #{maze_id} not found")
    return maze


@router.put(
    "/{maze_id}",
    response_model=MazeResponse,
    dependencies=[Depends(require_write_access)],
)
def update_maze(maze_id: int, maze_update: MazeUpdate, db: Session = Depends(get_db)):
    db_maze = db.query(MazeModel).filter(MazeModel.id == maze_id).first()
    if not db_maze:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Maze #{maze_id} not found")

    update_dict = maze_update.model_dump(exclude_unset=True)

    # Validate combined state
    rows = update_dict.get("rows", db_maze.rows)
    cols = update_dict.get("columns", db_maze.columns)
    start = update_dict.get("start_position", db_maze.start_position)
    goal = update_dict.get("goal_position", db_maze.goal_position)
    obstacles = update_dict.get("obstacles", db_maze.obstacles)

    val = MazeValidator.validate_maze(rows, cols, start, goal, obstacles)
    if not val["is_valid"]:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={"message": "Invalid maze updates", "errors": val["errors"]},
        )

    for field, field_val in update_dict.items():
        if field in ["movement_dynamics", "rewards"] and isinstance(field_val, dict):
            setattr(db_maze, field, field_val)
        else:
            setattr(db_maze, field, field_val)

    try:
        db.commit()
        db.refresh(db_maze)
        return db_maze
    except SQLAlchemyError:
        db.rollback()
        logger.exception("Failed to update maze #%s", maze_id)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Database persistence error while updating maze.",
        )


@router.delete(
    "/{maze_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_write_access)],
)
def delete_maze(maze_id: int, db: Session = Depends(get_db)):
    db_maze = db.query(MazeModel).filter(MazeModel.id == maze_id).first()
    if not db_maze:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Maze #{maze_id} not found")
    try:
        db.delete(db_maze)
        db.commit()
        return None
    except SQLAlchemyError:
        db.rollback()
        logger.exception("Failed to delete maze #%s", maze_id)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Database persistence error while deleting maze.",
        )


@router.post("/validate", response_model=MazeValidateResponse)
def validate_maze_endpoint(req: MazeValidateRequest):
    result = MazeValidator.validate_maze(
        rows=req.rows,
        columns=req.columns,
        start_position=req.start_position,
        goal_position=req.goal_position,
        obstacles=req.obstacles,
    )
    return result


@router.post("/generate")
def generate_maze_endpoint(req: MazeGenerateRequest):
    generated = MazeGenerator.generate(
        preset=req.preset,
        rows=req.rows,
        columns=req.columns,
        seed=req.seed,
        guarantee_reachable=req.guarantee_reachable,
    )
    return generated

