from datetime import datetime
from sqlalchemy import (
    Column,
    Integer,
    String,
    Text,
    Float,
    Boolean,
    DateTime,
    ForeignKey,
    JSON,
)
from sqlalchemy.orm import relationship
from app.persistence.database import Base


class MazeModel(Base):
    __tablename__ = "mazes"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    name = Column(String(255), nullable=False, index=True)
    description = Column(Text, nullable=True)
    rows = Column(Integer, nullable=False, default=8)
    columns = Column(Integer, nullable=False, default=8)
    start_position = Column(JSON, nullable=False)  # [row, col]
    goal_position = Column(JSON, nullable=False)   # [row, col]
    obstacles = Column(JSON, nullable=False, default=list)  # list of [row, col]
    movement_dynamics = Column(JSON, nullable=False)  # {intended_prob, slip_left, slip_right}
    rewards = Column(JSON, nullable=False)  # {step_reward, goal_reward, collision_penalty}
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    experiments = relationship("ExperimentModel", back_populates="maze", cascade="all, delete-orphan")


class ExperimentModel(Base):
    __tablename__ = "experiments"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    name = Column(String(255), nullable=False)
    maze_id = Column(Integer, ForeignKey("mazes.id", ondelete="SET NULL"), nullable=True)
    maze_snapshot = Column(JSON, nullable=False)
    configuration = Column(JSON, nullable=False)
    random_seeds = Column(JSON, nullable=False, default=lambda: [42])
    status = Column(String(50), nullable=False, default="queued", index=True)  # queued, running, completed, failed, cancelled
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    started_at = Column(DateTime, nullable=True)
    finished_at = Column(DateTime, nullable=True)
    error_message = Column(Text, nullable=True)

    maze = relationship("MazeModel", back_populates="experiments")
    runs = relationship("AlgorithmRunModel", back_populates="experiment", cascade="all, delete-orphan")


class AlgorithmRunModel(Base):
    __tablename__ = "algorithm_runs"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    experiment_id = Column(Integer, ForeignKey("experiments.id", ondelete="CASCADE"), nullable=False, index=True)
    algorithm_identifier = Column(String(50), nullable=False, index=True)
    algorithm_configuration = Column(JSON, nullable=False)
    status = Column(String(50), nullable=False, default="queued", index=True)
    progress = Column(Float, nullable=False, default=0.0)
    planning_or_training_duration = Column(Float, nullable=True, default=0.0)
    diagnostic_summary = Column(JSON, nullable=True)
    policy = Column(JSON, nullable=True)
    value_table = Column(JSON, nullable=True)
    q_table = Column(JSON, nullable=True)
    seed_artifacts = Column(JSON, nullable=True)  # Per-seed {seed: {policy, value_table, q_table, diagnostic_summary, sample_trajectory, evaluation_metrics, training_history}}
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    completed_at = Column(DateTime, nullable=True)

    experiment = relationship("ExperimentModel", back_populates="runs")
    training_history = relationship("TrainingHistoryModel", back_populates="run", cascade="all, delete-orphan")
    evaluation_result = relationship("EvaluationResultModel", back_populates="run", uselist=False, cascade="all, delete-orphan")


class TrainingHistoryModel(Base):
    __tablename__ = "training_history"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    run_id = Column(Integer, ForeignKey("algorithm_runs.id", ondelete="CASCADE"), nullable=False, index=True)
    seed = Column(Integer, nullable=True, index=True)
    episode = Column(Integer, nullable=False)
    cumulative_reward = Column(Float, nullable=False)
    steps = Column(Integer, nullable=False)
    collisions = Column(Integer, nullable=False, default=0)
    success = Column(Boolean, nullable=False, default=False)

    run = relationship("AlgorithmRunModel", back_populates="training_history")


class EvaluationResultModel(Base):
    __tablename__ = "evaluation_results"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    run_id = Column(Integer, ForeignKey("algorithm_runs.id", ondelete="CASCADE"), nullable=False, unique=True)
    success_rate = Column(Float, nullable=False, default=0.0)
    average_path_length = Column(Float, nullable=False, default=0.0)
    average_cumulative_reward = Column(Float, nullable=False, default=0.0)
    collision_rate = Column(Float, nullable=False, default=0.0)
    evaluation_episodes = Column(Integer, nullable=False, default=100)
    sample_trajectory = Column(JSON, nullable=True)  # List of {step, state, action, reward, collision, done}
    result_statistics = Column(JSON, nullable=True)

    run = relationship("AlgorithmRunModel", back_populates="evaluation_result")

