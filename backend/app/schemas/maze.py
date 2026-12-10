from typing import List, Optional
from datetime import datetime
from pydantic import BaseModel, Field, ConfigDict


class MovementDynamicsSchema(BaseModel):
    intended_prob: float = Field(default=0.8, ge=0.0, le=1.0)
    slip_left_prob: float = Field(default=0.1, ge=0.0, le=1.0)
    slip_right_prob: float = Field(default=0.1, ge=0.0, le=1.0)


class RewardsSchema(BaseModel):
    step_reward: float = Field(default=-1.0)
    goal_reward: float = Field(default=100.0)
    collision_penalty: float = Field(default=-10.0)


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


class MazeCreate(MazeBase):
    pass


class MazeUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None
    rows: Optional[int] = Field(None, ge=3, le=50)
    columns: Optional[int] = Field(None, ge=3, le=50)
    start_position: Optional[List[int]] = None
    goal_position: Optional[List[int]] = None
    obstacles: Optional[List[List[int]]] = None
    movement_dynamics: Optional[MovementDynamicsSchema] = None
    rewards: Optional[RewardsSchema] = None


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
