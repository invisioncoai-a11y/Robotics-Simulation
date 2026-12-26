import logging
from collections import defaultdict
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional
from sqlalchemy import update
from sqlalchemy.orm import Session

from app.persistence.models import (
    ExperimentModel,
    AlgorithmRunModel,
    TrainingHistoryModel,
    EvaluationResultModel,
    MazeModel,
)
from app.core.environment import GridWorldEnv
from app.core.maze_validator import MazeValidator
from app.algorithms.registry import create_algorithm, ALGORITHM_METADATA
from app.schemas.experiment import ExperimentCreate

logger = logging.getLogger(__name__)


class ExperimentService:
    @staticmethod
    def claim_experiment(db: Session, experiment_id: int) -> bool:
        """Atomically transition an experiment from 'queued' to 'running'.

        Returns True only for the single caller that wins the claim, preventing
        duplicate concurrent execution between FastAPI BackgroundTasks and worker processes.
        """
        stmt = (
            update(ExperimentModel)
            .where(
                ExperimentModel.id == experiment_id,
                ExperimentModel.status == "queued",
            )
            .values(status="running", started_at=datetime.utcnow())
        )
        result = db.execute(stmt)
        db.commit()
        return result.rowcount == 1

    @staticmethod
    def claim_next_queued_experiment(db: Session) -> Optional[int]:
        """Atomically claim the oldest queued experiment for execution."""
        candidates = (
            db.query(ExperimentModel.id)
            .filter(ExperimentModel.status == "queued")
            .order_by(ExperimentModel.created_at.asc())
            .limit(5)
            .all()
        )
        for (exp_id,) in candidates:
            if ExperimentService.claim_experiment(db, exp_id):
                return exp_id
        return None

    @staticmethod
    def recover_stale_running_experiments(db: Session, stale_after_seconds: int = 300) -> int:
        """Re-queue experiments orphaned in 'running' state after a worker crash or restart.

        Never touches 'completed', 'failed', 'cancelled', or already-'queued' experiments.
        """
        query = db.query(ExperimentModel).filter(ExperimentModel.status == "running")
        if stale_after_seconds > 0:
            cutoff = datetime.utcnow() - timedelta(seconds=stale_after_seconds)
            query = query.filter(
                (ExperimentModel.started_at.is_(None)) | (ExperimentModel.started_at <= cutoff)
            )
        stale_experiments = query.all()
        recovered = 0
        for exp in stale_experiments:
            exp.status = "queued"
            exp.started_at = None
            for run in exp.runs:
                if run.status == "running":
                    run.status = "queued"
                    run.progress = 0.0
            recovered += 1
        if recovered > 0:
            db.commit()
        return recovered

    @staticmethod
    def create_experiment(db: Session, exp_data: ExperimentCreate) -> ExperimentModel:
        # Resolve maze snapshot
        if exp_data.maze_id:
            maze_record = db.query(MazeModel).filter(MazeModel.id == exp_data.maze_id).first()
            if not maze_record:
                raise ValueError(f"Maze with ID {exp_data.maze_id} not found")
            maze_snapshot = {
                "name": maze_record.name,
                "rows": maze_record.rows,
                "columns": maze_record.columns,
                "start_position": maze_record.start_position,
                "goal_position": maze_record.goal_position,
                "obstacles": maze_record.obstacles,
                "movement_dynamics": maze_record.movement_dynamics,
                "rewards": maze_record.rewards,
            }
            maze_id = maze_record.id
        elif exp_data.maze_definition:
            val = MazeValidator.validate_maze(
                rows=exp_data.maze_definition.rows,
                columns=exp_data.maze_definition.columns,
                start_position=exp_data.maze_definition.start_position,
                goal_position=exp_data.maze_definition.goal_position,
                obstacles=exp_data.maze_definition.obstacles,
            )
            if not val["is_valid"]:
                raise ValueError(f"Invalid inline maze definition: {'; '.join(val['errors'])}")
            maze_snapshot = exp_data.maze_definition.model_dump()
            maze_id = None
        else:
            raise ValueError("Either maze_id or maze_definition must be provided")

        experiment = ExperimentModel(
            name=exp_data.name,
            maze_id=maze_id,
            maze_snapshot=maze_snapshot,
            configuration={
                "algorithms": [a.model_dump() for a in exp_data.algorithms],
                "evaluation_episodes": exp_data.evaluation_episodes,
            },
            random_seeds=exp_data.random_seeds,
            status="queued",
            created_at=datetime.utcnow(),
        )
        db.add(experiment)
        db.flush()

        for algo_cfg in exp_data.algorithms:
            run = AlgorithmRunModel(
                experiment_id=experiment.id,
                algorithm_identifier=algo_cfg.algorithm_id,
                algorithm_configuration=algo_cfg.parameters,
                status="queued",
                progress=0.0,
                created_at=datetime.utcnow(),
            )
            db.add(run)

        db.commit()
        db.refresh(experiment)
        return experiment

    @staticmethod
    def execute_experiment(
        db: Session,
        experiment_id: int,
        already_claimed: bool = False,
    ) -> ExperimentModel:
        experiment = db.query(ExperimentModel).filter(ExperimentModel.id == experiment_id).first()
        if not experiment:
            raise ValueError(f"Experiment {experiment_id} not found")

        if not already_claimed:
            if not ExperimentService.claim_experiment(db, experiment_id):
                db.refresh(experiment)
                return experiment
            db.refresh(experiment)

        snapshot = experiment.maze_snapshot
        eval_episodes = experiment.configuration.get("evaluation_episodes", 50)
        seeds = experiment.random_seeds if experiment.random_seeds else [42]

        try:
            for run in experiment.runs:
                db.refresh(experiment)
                if experiment.status == "cancelled":
                    run.status = "cancelled"
                    db.commit()
                    continue

                run.status = "running"
                run.progress = 5.0
                db.commit()

                seed_metrics: List[Dict[str, Any]] = []
                per_seed_artifacts: Dict[str, Dict[str, Any]] = {}
                cancelled_mid_run = False

                # Genuine Multi-Seed Execution Loop: preserve every seed's artifacts independently
                for s_idx, current_seed in enumerate(seeds):
                    db.refresh(experiment)
                    if experiment.status == "cancelled":
                        cancelled_mid_run = True
                        break

                    dynamics = snapshot.get("movement_dynamics", {})
                    rewards = snapshot.get("rewards", {})
                    env = GridWorldEnv(
                        rows=snapshot["rows"],
                        columns=snapshot["columns"],
                        start_position=tuple(snapshot["start_position"]),
                        goal_position=tuple(snapshot["goal_position"]),
                        obstacles=[tuple(o) for o in snapshot.get("obstacles", [])],
                        intended_prob=dynamics.get("intended_prob", 0.8),
                        slip_left_prob=dynamics.get("slip_left_prob", 0.1),
                        slip_right_prob=dynamics.get("slip_right_prob", 0.1),
                        step_reward=rewards.get("step_reward", -1.0),
                        goal_reward=rewards.get("goal_reward", 100.0),
                        collision_penalty=rewards.get("collision_penalty", -10.0),
                        seed=current_seed,
                    )

                    algo_id = run.algorithm_identifier
                    cfg = dict(run.algorithm_configuration)
                    cfg["seed"] = current_seed

                    algorithm = create_algorithm(algo_id, env, cfg)

                    def update_progress(p: float):
                        overall_progress = (s_idx * 100.0 + p) / len(seeds)
                        run.progress = round(overall_progress, 1)
                        db.commit()

                    # Execute training or planning for this seed
                    diag = dict(algorithm.train_or_plan(progress_callback=update_progress))
                    diag["seed"] = current_seed
                    policy_ser = algorithm.serialize_policy()
                    v_table_ser = algorithm.serialize_value_table()
                    q_table_ser = algorithm.serialize_q_table()

                    # Sample training history for this seed (at most 100 points per seed)
                    sampled_seed_history: List[Dict[str, Any]] = []
                    if algorithm.training_history:
                        sample_stride = max(1, len(algorithm.training_history) // 100)
                        sampled_seed_history = list(algorithm.training_history[::sample_stride])
                        if algorithm.training_history[-1] not in sampled_seed_history:
                            sampled_seed_history.append(algorithm.training_history[-1])
                        for pt in sampled_seed_history:
                            hist_row = TrainingHistoryModel(
                                run_id=run.id,
                                seed=current_seed,
                                episode=pt["episode"],
                                cumulative_reward=pt["cumulative_reward"],
                                steps=pt["steps"],
                                collisions=pt["collisions"],
                                success=pt["success"],
                            )
                            db.add(hist_row)

                    # Evaluate with independent seed
                    eval_metrics = algorithm.evaluate(
                        episodes=eval_episodes,
                        max_steps=200,
                        seed=current_seed + 1000,
                    )
                    eval_metrics["duration"] = algorithm.execution_duration
                    eval_metrics["seed"] = current_seed
                    seed_metrics.append(eval_metrics)

                    per_seed_artifacts[str(current_seed)] = {
                        "seed": current_seed,
                        "policy": policy_ser,
                        "value_table": v_table_ser,
                        "q_table": q_table_ser,
                        "diagnostic_summary": diag,
                        "sample_trajectory": eval_metrics.get("sample_trajectory"),
                        "training_history": sampled_seed_history,
                        "evaluation_metrics": {
                            "success_rate": eval_metrics["success_rate"],
                            "average_path_length": eval_metrics["average_path_length"],
                            "average_cumulative_reward": eval_metrics["average_cumulative_reward"],
                            "collision_rate": eval_metrics["collision_rate"],
                            "duration": eval_metrics["duration"],
                            "evaluation_duration": eval_metrics.get("evaluation_duration", 0.0),
                        },
                    }

                if cancelled_mid_run:
                    db.rollback()
                    run.status = "cancelled"
                    db.commit()
                    continue

                # Select one consistent representative seed for all top-level artifacts (no mixing across seeds)
                rep_metric = max(
                    seed_metrics,
                    key=lambda m: (m["success_rate"], m["average_cumulative_reward"]),
                )
                rep_seed = rep_metric["seed"]
                rep_art = per_seed_artifacts[str(rep_seed)]
                rep_diag = dict(rep_art["diagnostic_summary"])
                rep_diag["representative_seed"] = rep_seed

                # Statistical Aggregation across all random seeds
                import numpy as np
                mean_success = round(float(np.mean([m["success_rate"] for m in seed_metrics])), 2)
                std_success = round(float(np.std([m["success_rate"] for m in seed_metrics])), 2)
                mean_path = round(float(np.mean([m["average_path_length"] for m in seed_metrics])), 2)
                std_path = round(float(np.std([m["average_path_length"] for m in seed_metrics])), 2)
                mean_reward = round(float(np.mean([m["average_cumulative_reward"] for m in seed_metrics])), 2)
                std_reward = round(float(np.std([m["average_cumulative_reward"] for m in seed_metrics])), 2)
                mean_collision = round(float(np.mean([m["collision_rate"] for m in seed_metrics])), 2)
                std_collision = round(float(np.std([m["collision_rate"] for m in seed_metrics])), 2)
                mean_duration = round(float(np.mean([m["duration"] for m in seed_metrics])), 4)
                std_duration = round(float(np.std([m["duration"] for m in seed_metrics])), 4)
                mean_eval_duration = round(float(np.mean([m.get("evaluation_duration", 0.0) for m in seed_metrics])), 4)

                run.diagnostic_summary = rep_diag
                run.planning_or_training_duration = mean_duration
                run.policy = rep_art["policy"]
                run.value_table = rep_art["value_table"]
                run.q_table = rep_art["q_table"]
                run.seed_artifacts = per_seed_artifacts

                eval_record = EvaluationResultModel(
                    run_id=run.id,
                    success_rate=mean_success,
                    average_path_length=mean_path,
                    average_cumulative_reward=mean_reward,
                    collision_rate=mean_collision,
                    evaluation_episodes=eval_episodes,
                    sample_trajectory=rep_art["sample_trajectory"],
                    result_statistics={
                        "multi_seed": len(seeds) > 1,
                        "seeds": seeds,
                        "num_seeds": len(seeds),
                        "representative_seed": rep_seed,
                        "evaluation_duration": mean_eval_duration,
                        "std_reward": std_reward,
                        "std_path_length": std_path,
                        "std_success_rate": std_success,
                        "std_collision_rate": std_collision,
                        "std_duration": std_duration,
                        "seed_runs": [
                            {
                                "seed": m["seed"],
                                "success_rate": m["success_rate"],
                                "average_path_length": m["average_path_length"],
                                "average_cumulative_reward": m["average_cumulative_reward"],
                                "collision_rate": m["collision_rate"],
                                "duration": m["duration"],
                            }
                            for m in seed_metrics
                        ],
                    },
                )
                db.add(eval_record)

                run.status = "completed"
                run.progress = 100.0
                run.completed_at = datetime.utcnow()
                db.commit()

            db.refresh(experiment)
            if experiment.status != "cancelled":
                experiment.status = "completed"
                experiment.finished_at = datetime.utcnow()
                db.commit()

        except Exception as e:
            logger.exception(f"Experiment {experiment_id} execution failed: {e}")
            db.rollback()
            exp_fail = db.query(ExperimentModel).filter(ExperimentModel.id == experiment_id).first()
            if exp_fail:
                exp_fail.status = "failed"
                exp_fail.error_message = str(e)
                exp_fail.finished_at = datetime.utcnow()
                for r in exp_fail.runs:
                    if r.status == "running":
                        r.status = "failed"
                db.commit()

        db.refresh(experiment)
        return experiment

    @staticmethod
    def get_comparison(db: Session, experiment_id: int) -> Dict[str, Any]:
        experiment = db.query(ExperimentModel).filter(ExperimentModel.id == experiment_id).first()
        if not experiment:
            raise ValueError(f"Experiment {experiment_id} not found")

        meta_map = {m["id"]: m for m in ALGORITHM_METADATA}
        metrics_table = []
        training_curves: Dict[str, List[Dict[str, Any]]] = {}
        convergence_data: Dict[str, List[Dict[str, Any]]] = {}
        convergence_meta: Dict[str, Dict[str, Any]] = {}

        algo_counts: Dict[str, int] = {}
        for r in experiment.runs:
            algo_counts[r.algorithm_identifier] = algo_counts.get(r.algorithm_identifier, 0) + 1

        for run in experiment.runs:
            meta = meta_map.get(run.algorithm_identifier, {
                "name": run.algorithm_identifier,
                "category": "Unknown",
            })
            eval_res = run.evaluation_result
            base_name = meta.get("name", run.algorithm_identifier)
            cfg = run.algorithm_configuration or {}

            # Differentiate algorithm display names when multiple instances exist
            if algo_counts.get(run.algorithm_identifier, 0) > 1:
                if "epsilon" in cfg:
                    if cfg.get("is_decaying"):
                        algo_display_name = f"{base_name} (decay ε={cfg.get('epsilon', 1.0)})"
                    else:
                        algo_display_name = f"{base_name} (ε={cfg.get('epsilon')})"
                elif "planning_steps" in cfg:
                    algo_display_name = f"{base_name} (k={cfg.get('planning_steps')})"
                elif "alpha" in cfg:
                    algo_display_name = f"{base_name} (α={cfg.get('alpha')})"
                elif "gamma" in cfg:
                    algo_display_name = f"{base_name} (γ={cfg.get('gamma')})"
                else:
                    algo_display_name = f"{base_name} #{run.id}"
            else:
                algo_display_name = base_name

            # Guard against rare display-name collisions
            if algo_display_name in training_curves or algo_display_name in convergence_data:
                algo_display_name = f"{algo_display_name} #{run.id}"

            metrics_table.append({
                "algorithm_identifier": run.algorithm_identifier,
                "run_id": run.id,
                "algorithm_name": algo_display_name,
                "category": meta.get("category", "General"),
                "success_rate": eval_res.success_rate if eval_res else 0.0,
                "average_path_length": eval_res.average_path_length if eval_res else 0.0,
                "average_cumulative_reward": eval_res.average_cumulative_reward if eval_res else 0.0,
                "collision_rate": eval_res.collision_rate if eval_res else 0.0,
                "execution_duration": run.planning_or_training_duration or 0.0,
                "evaluation_duration": eval_res.result_statistics.get("evaluation_duration", 0.0) if (eval_res and eval_res.result_statistics) else 0.0,
            })

            # Training curves: average across seeds per episode when multiple seeds exist; backward compatible with seed=None
            if run.training_history:
                by_episode: Dict[int, List[TrainingHistoryModel]] = defaultdict(list)
                for h in run.training_history:
                    by_episode[h.episode].append(h)

                averaged_curve = []
                for ep_num in sorted(by_episode.keys()):
                    pts = by_episode[ep_num]
                    n_pts = len(pts)
                    averaged_curve.append({
                        "episode": ep_num,
                        "cumulative_reward": round(sum(p.cumulative_reward for p in pts) / n_pts, 2),
                        "steps": round(sum(p.steps for p in pts) / n_pts, 2),
                        "collisions": round(sum(p.collisions for p in pts) / n_pts, 2),
                        "success": (sum(1 for p in pts if p.success) / n_pts) >= 0.5,
                        "num_seeds": n_pts,
                    })
                training_curves[algo_display_name] = averaged_curve

            # Convergence delta for planning algorithms
            if run.diagnostic_summary and "convergence_history" in run.diagnostic_summary:
                diag = run.diagnostic_summary
                convergence_data[algo_display_name] = diag["convergence_history"]
                convergence_meta[algo_display_name] = {
                    "algorithm": diag.get("algorithm", algo_display_name),
                    "converged": diag.get("converged", diag.get("policy_stable", True)),
                    "threshold": diag.get("theta", diag.get("theta_eval")),
                    "iterations": diag.get("iterations", diag.get("policy_iterations", len(diag["convergence_history"]))),
                    "final_delta": diag.get("final_delta", diag["convergence_history"][-1].get("delta") if diag["convergence_history"] else None),
                }

        # Formulate academic rule-based insights
        insights = []
        if metrics_table:
            best_success = max(metrics_table, key=lambda x: x["success_rate"])
            insights.append(
                f"Highest Success Rate: {best_success['algorithm_name']} achieved {best_success['success_rate']}% goal completion across evaluation episodes."
            )

            valid_paths = [m for m in metrics_table if m["success_rate"] > 0]
            if valid_paths:
                best_path = min(valid_paths, key=lambda x: x["average_path_length"])
                insights.append(
                    f"Optimal Path Efficiency: {best_path['algorithm_name']} navigated to the goal with an average of {best_path['average_path_length']} steps."
                )

            best_reward = max(metrics_table, key=lambda x: x["average_cumulative_reward"])
            insights.append(
                f"Maximum Cumulative Return: {best_reward['algorithm_name']} earned the highest average reward of {best_reward['average_cumulative_reward']}."
            )

            # collision_rate is already stored as percentage in [0.0, 100.0]
            best_collision = min(metrics_table, key=lambda x: x["collision_rate"])
            insights.append(
                f"Safety & Collision Avoidance: {best_collision['algorithm_name']} exhibited the lowest collision rate ({round(best_collision['collision_rate'], 2)}%)."
            )

            planners = [m for m in metrics_table if "Planning" in m["category"]]
            learners = [m for m in metrics_table if "Reinforcement" in m["category"]]
            if planners and learners:
                avg_planner_time = sum(p["execution_duration"] for p in planners) / len(planners)
                avg_learner_time = sum(l["execution_duration"] for l in learners) / len(learners)
                insights.append(
                    f"Computational Trade-off: Model-based Dynamic Programming completed in an average of {round(avg_planner_time, 3)}s using global state transitions, while Model-free TD methods required {round(avg_learner_time, 3)}s of sample-based exploration."
                )

        return {
            "experiment_id": experiment.id,
            "experiment_name": experiment.name,
            "maze_name": experiment.maze_snapshot.get("name", "Custom Maze"),
            "status": experiment.status,
            "random_seeds": experiment.random_seeds or [42],
            "metrics_table": metrics_table,
            "insights": insights,
            "training_curves": training_curves,
            "convergence_data": convergence_data,
            "convergence_meta": convergence_meta,
        }

