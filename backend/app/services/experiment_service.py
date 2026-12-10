import logging
from datetime import datetime
from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session

from app.persistence.models import (
    ExperimentModel,
    AlgorithmRunModel,
    TrainingHistoryModel,
    EvaluationResultModel,
    MazeModel,
)
from app.core.environment import GridWorldEnv
from app.algorithms.registry import create_algorithm, ALGORITHM_METADATA
from app.schemas.experiment import ExperimentCreate

logger = logging.getLogger(__name__)


class ExperimentService:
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
    def execute_experiment(db: Session, experiment_id: int) -> ExperimentModel:
        experiment = db.query(ExperimentModel).filter(ExperimentModel.id == experiment_id).first()
        if not experiment:
            raise ValueError(f"Experiment {experiment_id} not found")

        if experiment.status == "cancelled":
            return experiment

        experiment.status = "running"
        experiment.started_at = datetime.utcnow()
        db.commit()

        snapshot = experiment.maze_snapshot
        eval_episodes = experiment.configuration.get("evaluation_episodes", 50)
        seeds = experiment.random_seeds if experiment.random_seeds else [42]

        try:
            for run in experiment.runs:
                if experiment.status == "cancelled":
                    run.status = "cancelled"
                    db.commit()
                    continue

                run.status = "running"
                run.progress = 5.0
                db.commit()

                seed_metrics = []
                last_diag = None
                last_policy = None
                last_v_table = None
                last_q_table = None
                sampled_history = []
                best_trajectory = None

                # Genuine Multi-Seed Execution Loop
                for s_idx, current_seed in enumerate(seeds):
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
                    diag = algorithm.train_or_plan(progress_callback=update_progress)
                    last_diag = diag
                    last_policy = algorithm.serialize_policy()
                    last_v_table = algorithm.serialize_value_table()
                    last_q_table = algorithm.serialize_q_table()

                    if s_idx == 0 and algorithm.training_history:
                        sampled_history = algorithm.training_history

                    # Evaluate with independent seed
                    eval_metrics = algorithm.evaluate(
                        episodes=eval_episodes,
                        max_steps=200,
                        seed=current_seed + 1000,
                    )
                    eval_metrics["duration"] = algorithm.execution_duration
                    eval_metrics["seed"] = current_seed
                    seed_metrics.append(eval_metrics)

                    if best_trajectory is None or (eval_metrics.get("sample_trajectory") and eval_metrics["success_rate"] >= 80.0):
                        best_trajectory = eval_metrics.get("sample_trajectory")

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

                run.diagnostic_summary = last_diag
                run.planning_or_training_duration = mean_duration
                run.policy = last_policy
                run.value_table = last_v_table
                run.q_table = last_q_table

                # Save sampled training history (limit to at most 100 points)
                if sampled_history:
                    sample_stride = max(1, len(sampled_history) // 100)
                    for pt in sampled_history[::sample_stride]:
                        hist_row = TrainingHistoryModel(
                            run_id=run.id,
                            episode=pt["episode"],
                            cumulative_reward=pt["cumulative_reward"],
                            steps=pt["steps"],
                            collisions=pt["collisions"],
                            success=pt["success"],
                        )
                        db.add(hist_row)

                eval_record = EvaluationResultModel(
                    run_id=run.id,
                    success_rate=mean_success,
                    average_path_length=mean_path,
                    average_cumulative_reward=mean_reward,
                    collision_rate=mean_collision,
                    evaluation_episodes=eval_episodes,
                    sample_trajectory=best_trajectory,
                    result_statistics={
                        "multi_seed": len(seeds) > 1,
                        "seeds": seeds,
                        "num_seeds": len(seeds),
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

            experiment.status = "completed"
            experiment.finished_at = datetime.utcnow()
            db.commit()

        except Exception as e:
            logger.exception(f"Experiment {experiment_id} execution failed: {e}")
            experiment.status = "failed"
            experiment.error_message = str(e)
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

            # Training curves uniquely keyed so multiple runs don't overwrite each other
            if run.training_history:
                training_curves[algo_display_name] = [
                    {
                        "episode": h.episode,
                        "cumulative_reward": h.cumulative_reward,
                        "steps": h.steps,
                        "collisions": h.collisions,
                        "success": h.success,
                    }
                    for h in run.training_history
                ]

            # Convergence delta for planning algorithms
            if run.diagnostic_summary and "convergence_history" in run.diagnostic_summary:
                convergence_data[algo_display_name] = run.diagnostic_summary["convergence_history"]

        # Formulate academic rule-based insights
        insights = []
        if metrics_table:
            # Highest success rate
            best_success = max(metrics_table, key=lambda x: x["success_rate"])
            insights.append(
                f"Highest Success Rate: {best_success['algorithm_name']} achieved {best_success['success_rate']}% goal completion across evaluation episodes."
            )

            # Shortest average path
            valid_paths = [m for m in metrics_table if m["success_rate"] > 0]
            if valid_paths:
                best_path = min(valid_paths, key=lambda x: x["average_path_length"])
                insights.append(
                    f"Optimal Path Efficiency: {best_path['algorithm_name']} navigated to the goal with an average of {best_path['average_path_length']} steps."
                )

            # Highest average cumulative reward
            best_reward = max(metrics_table, key=lambda x: x["average_cumulative_reward"])
            insights.append(
                f"Maximum Cumulative Return: {best_reward['algorithm_name']} earned the highest average reward of {best_reward['average_cumulative_reward']}."
            )

            # Lowest collision rate
            best_collision = min(metrics_table, key=lambda x: x["collision_rate"])
            insights.append(
                f"Safety & Collision Avoidance: {best_collision['algorithm_name']} exhibited the lowest collision rate ({round(best_collision['collision_rate'] * 100, 2)}%)."
            )

            # Computational distinction insight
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
            "metrics_table": metrics_table,
            "insights": insights,
            "training_curves": training_curves,
            "convergence_data": convergence_data,
        }

