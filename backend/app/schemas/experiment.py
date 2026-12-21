from typing import List, Dict, Any, Optional
from datetime import datetime
from pydantic import BaseModel, Field, ConfigDict
from app.schemas.maze import MazeBase


class AlgorithmConfigRequest(BaseModel):
    algorithm_id: str  # value_iteration, policy_iteration, q_learning, sarsa
    parameters: Dict[str, Any] = Field(default_factory=dict)


class ExperimentCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    maze_id: Optional[int] = None
    maze_definition: Optional[MazeBase] = None
    algorithms: List[AlgorithmConfigRequest] = Field(..., min_length=1)
    random_seeds: List[int] = Field(default_factory=lambda: [42])
    evaluation_episodes: int = Field(default=50, ge=1, le=500)


class TrainingHistoryPoint(BaseModel):
    episode: int
    seed: Optional[int] = None
    cumulative_reward: float
    steps: int
    collisions: int
    success: bool
    epsilon: Optional[float] = None

    model_config = ConfigDict(from_attributes=True)


class EvaluationResultResponse(BaseModel):
    success_rate: float
    average_path_length: float
    average_cumulative_reward: float
    collision_rate: float  # Percentage in [0.0, 100.0]: (total_collisions / total_executed_steps) * 100
    evaluation_episodes: int
    sample_trajectory: Optional[List[Dict[str, Any]]] = None
    result_statistics: Optional[Dict[str, Any]] = None

    model_config = ConfigDict(from_attributes=True)


class AlgorithmRunResponse(BaseModel):
    id: int
    experiment_id: int
    algorithm_identifier: str
    algorithm_configuration: Dict[str, Any]
    status: str
    progress: float
    planning_or_training_duration: Optional[float] = 0.0
    diagnostic_summary: Optional[Dict[str, Any]] = None
    policy: Optional[Dict[str, int]] = None
    value_table: Optional[Dict[str, float]] = None
    q_table: Optional[Dict[str, Dict[str, float]]] = None
    seed_artifacts: Optional[Dict[str, Any]] = None
    training_history: Optional[List[TrainingHistoryPoint]] = None
    evaluation_result: Optional[EvaluationResultResponse] = None
    created_at: datetime
    completed_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


class ExperimentResponse(BaseModel):
    id: int
    name: str
    maze_id: Optional[int] = None
    maze_snapshot: Dict[str, Any]
    configuration: Dict[str, Any]
    random_seeds: List[int]
    status: str
    created_at: datetime
    started_at: Optional[datetime] = None
    finished_at: Optional[datetime] = None
    error_message: Optional[str] = None
    runs: List[AlgorithmRunResponse] = Field(default_factory=list)

    model_config = ConfigDict(from_attributes=True)


class MetricComparisonItem(BaseModel):
    algorithm_identifier: str
    run_id: int
    algorithm_name: str
    category: str
    success_rate: float
    average_path_length: float
    average_cumulative_reward: float
    collision_rate: float
    execution_duration: float
    evaluation_duration: float


class ComparisonResponse(BaseModel):
    experiment_id: int
    experiment_name: str
    maze_name: str
    status: str
    random_seeds: List[int] = Field(default_factory=list)
    metrics_table: List[MetricComparisonItem]
    insights: List[str]
    training_curves: Dict[str, List[Dict[str, Any]]]
    convergence_data: Dict[str, List[Dict[str, Any]]]
    convergence_meta: Dict[str, Dict[str, Any]] = Field(default_factory=dict)
