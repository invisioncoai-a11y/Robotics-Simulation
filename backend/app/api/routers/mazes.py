from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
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

router = APIRouter(prefix="/mazes", tags=["Mazes"])


@router.get("", response_model=List[MazeResponse])
def get_all_mazes(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db),
):
    mazes = db.query(MazeModel).order_by(MazeModel.created_at.desc()).offset(skip).limit(limit).all()
    return mazes


@router.post("", response_model=MazeResponse, status_code=status.HTTP_201_CREATED)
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
    db.add(db_maze)
    db.commit()
    db.refresh(db_maze)
    return db_maze


@router.get("/{maze_id}", response_model=MazeResponse)
def get_maze(maze_id: int, db: Session = Depends(get_db)):
    maze = db.query(MazeModel).filter(MazeModel.id == maze_id).first()
    if not maze:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Maze #{maze_id} not found")
    return maze


@router.put("/{maze_id}", response_model=MazeResponse)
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

    for field, val in update_dict.items():
        if field in ["movement_dynamics", "rewards"] and isinstance(val, dict):
            setattr(db_maze, field, val)
        else:
            setattr(db_maze, field, val)

    db.commit()
    db.refresh(db_maze)
    return db_maze


@router.delete("/{maze_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_maze(maze_id: int, db: Session = Depends(get_db)):
    db_maze = db.query(MazeModel).filter(MazeModel.id == maze_id).first()
    if not db_maze:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Maze #{maze_id} not found")
    db.delete(db_maze)
    db.commit()
    return None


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

