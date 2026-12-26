import math
from typing import Any, List, Optional
from datetime import datetime
from pydantic import BaseModel, Field, ConfigDict, field_validator, model_validator


def _ensure_coord_pair(coord: Any, label: str) -> List[int]:
    if not isinstance(coord, (list, tuple)) or len(coord) != 2:
        raise ValueError(f"{label} must be a 2-element [row, col] coordinate")
    r, c = coord[0], coord[1]
    if isinstance(r, bool) or isinstance(c, bool) or not isinstance(r, int) or not isinstance(c, int):
        raise ValueError(f"{label} coordinates must be integers")
    return [r, c]


def _ensure_obstacle_list(obstacles: Any) -> List[List[int]]:
    if not isinstance(obstacles, list):
        raise ValueError("obstacles must be a list of [row, col] coordinates")
    return [_ensure_coord_pair(obs, f"Obstacle #{idx}") for idx, obs in enumerate(obstacles)]


class MovementDynamicsSchema(BaseModel):
    intended_prob: float = Field(default=0.8, ge=0.0, le=1.0)
    slip_left_prob: float = Field(default=0.1, ge=0.0, le=1.0)
    slip_right_prob: float = Field(default=0.1, ge=0.0, le=1.0)

    @model_validator(mode="after")
    def validate_probability_sum(self) -> "MovementDynamicsSchema":
        probs = (self.intended_prob, self.slip_left_prob, self.slip_right_prob)
        if not all(math.isfinite(p) for p in probs):
            raise ValueError("Movement probabilities must be finite numbers")
        total = sum(probs)
        if abs(total - 1.0) > 1e-6:
            raise ValueError(
                f"Movement probabilities must sum to 1.0 (got {total:.6f})"
            )
        return self


class RewardsSchema(BaseModel):
    step_reward: float = Field(default=-1.0)
    goal_reward: float = Field(default=100.0)
    collision_penalty: float = Field(default=-10.0)

    @model_validator(mode="after")
    def validate_finite_rewards(self) -> "RewardsSchema":
        if not all(math.isfinite(r) for r in (self.step_reward, self.goal_reward, self.collision_penalty)):
            raise ValueError("Reward values must be finite numbers")
        return self


class MazeBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    rows: int = Field(default=8, ge=3, le=50)
    columns: int = Field(default=8, ge=3, le=50)
    start_position: List[int] = Field(..., min_length=2, max_length=2)  # [row, col]
    goal_position: List[int] = Field(..., min_length=2, max_length=2)   # [row, col]
    obstacles: List[List[int]] = Field(default_factory=list)             # [[r, c], ...]
    movement_dynamics: MovementDynamicsSchema = Field(default_factory=MovementDynamicsSchema)
    rewards: RewardsSchema = Field(default_factory=RewardsSchema)

    @field_validator("name")
    @classmethod
    def validate_non_empty_name(cls, v: str) -> str:
        stripped = v.strip()
        if not stripped:
            raise ValueError("Maze name cannot be blank")
        return stripped

    @field_validator("start_position", mode="before")
    @classmethod
    def validate_start_coord(cls, v: Any) -> List[int]:
        return _ensure_coord_pair(v, "start_position")

    @field_validator("goal_position", mode="before")
    @classmethod
    def validate_goal_coord(cls, v: Any) -> List[int]:
        return _ensure_coord_pair(v, "goal_position")

    @field_validator("obstacles", mode="before")
    @classmethod
    def validate_obstacles_coords(cls, v: Any) -> List[List[int]]:
        if v is None:
            return []
        return _ensure_obstacle_list(v)


class MazeCreate(MazeBase):
    pass


class MazeUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None
    rows: Optional[int] = Field(None, ge=3, le=50)
    columns: Optional[int] = Field(None, ge=3, le=50)
    start_position: Optional[List[int]] = Field(default=None, min_length=2, max_length=2)
    goal_position: Optional[List[int]] = Field(default=None, min_length=2, max_length=2)
    obstacles: Optional[List[List[int]]] = None
    movement_dynamics: Optional[MovementDynamicsSchema] = None
    rewards: Optional[RewardsSchema] = None

    @field_validator("name")
    @classmethod
    def validate_non_empty_name(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        stripped = v.strip()
        if not stripped:
            raise ValueError("Maze name cannot be blank")
        return stripped

    @field_validator("start_position", mode="before")
    @classmethod
    def validate_start_coord(cls, v: Any) -> Optional[List[int]]:
        if v is None:
            return None
        return _ensure_coord_pair(v, "start_position")

    @field_validator("goal_position", mode="before")
    @classmethod
    def validate_goal_coord(cls, v: Any) -> Optional[List[int]]:
        if v is None:
            return None
        return _ensure_coord_pair(v, "goal_position")

    @field_validator("obstacles", mode="before")
    @classmethod
    def validate_obstacles_coords(cls, v: Any) -> Optional[List[List[int]]]:
        if v is None:
            return None
        return _ensure_obstacle_list(v)


class MazeResponse(MazeBase):
    id: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class MazeValidateRequest(BaseModel):
    rows: int = Field(default=8, ge=3, le=50)
    columns: int = Field(default=8, ge=3, le=50)
    start_position: List[int] = Field(..., min_length=2, max_length=2)
    goal_position: List[int] = Field(..., min_length=2, max_length=2)
    obstacles: List[List[int]] = Field(default_factory=list)

    @field_validator("start_position", mode="before")
    @classmethod
    def validate_start_coord(cls, v: Any) -> List[int]:
        return _ensure_coord_pair(v, "start_position")

    @field_validator("goal_position", mode="before")
    @classmethod
    def validate_goal_coord(cls, v: Any) -> List[int]:
        return _ensure_coord_pair(v, "goal_position")

    @field_validator("obstacles", mode="before")
    @classmethod
    def validate_obstacles_coords(cls, v: Any) -> List[List[int]]:
        if v is None:
            return []
        return _ensure_obstacle_list(v)


class MazeValidateResponse(BaseModel):
    is_valid: bool
    errors: List[str]
    is_reachable: bool
    shortest_path_length: Optional[int] = None
    reachable_cells_count: int
    total_cells: int
    obstacle_count: int


class MazeGenerateRequest(BaseModel):
    preset: str = Field(default="simple")  # empty, simple, complex, corridor, obstacle_dense, random
    rows: int = Field(default=8, ge=3, le=50)
    columns: int = Field(default=8, ge=3, le=50)
    seed: Optional[int] = None
    guarantee_reachable: bool = True
