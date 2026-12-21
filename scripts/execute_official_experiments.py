"""Reproducible Official Experiment Runner for AI630 Robotics and Planning.

Usage:
    python scripts/execute_official_experiments.py
    python scripts/execute_official_experiments.py --smoke-test
"""

import argparse
import csv
import json
import os
import shutil
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parent.parent
BACKEND_DIR = PROJECT_ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.persistence.database import Base, SessionLocal
from app.persistence.models import ExperimentModel, MazeModel
from app.persistence.seed import seed_default_mazes
from app.schemas.experiment import AlgorithmConfigRequest, ExperimentCreate
from app.services.experiment_service import ExperimentService

OFFICIAL_SEEDS = [42, 123, 999]
EVAL_EPISODES = 50


def backup_existing_results(output_dir: Path) -> Optional[Path]:
    """Creates a recoverable one-time backup of pre-existing experimental artifacts."""
    backup_dir = output_dir / "backup_historical_2026_10_27"
    if backup_dir.exists() or not output_dir.exists():
        return None
    has_artifacts = any(
        p.name not in ("backup_historical_2026_10_27", "smoke_test")
        for p in output_dir.iterdir()
    )
    if not has_artifacts:
        return None
    backup_dir.mkdir(parents=True, exist_ok=True)
    for item in output_dir.iterdir():
        if item.name in ("backup_historical_2026_10_27", "smoke_test"):
            continue
        dest = backup_dir / item.name
        if item.is_dir():
            shutil.copytree(item, dest, dirs_exist_ok=True)
        else:
            shutil.copy2(item, dest)
    return backup_dir


def get_or_create_benchmark_mazes(db) -> Dict[str, MazeModel]:
    """Ensures canonical benchmark mazes exist without altering existing rows."""
    if db.query(MazeModel).count() == 0:
        seed_default_mazes()

    def _find_by_name(name: str, fallback_id: int) -> MazeModel:
        m = db.query(MazeModel).filter(MazeModel.name == name).first()
        if m:
            return m
        m = db.query(MazeModel).filter(MazeModel.id == fallback_id).first()
        if m:
            return m
        raise RuntimeError(f"Required benchmark maze '{name}' not found in database.")

    return {
        "benchmark": _find_by_name("AI630 Benchmark 8x8", 1),
        "simple": _find_by_name("Simple Corridor 8x8", 2),
        "complex": _find_by_name("Complex Serpentine 8x8", 3),
    }


def run_and_collect(
    db,
    name: str,
    algorithms: List[AlgorithmConfigRequest],
    seeds: List[int],
    eval_episodes: int,
    maze_id: Optional[int] = None,
    maze_definition: Optional[Dict[str, Any]] = None,
) -> ExperimentModel:
    req = ExperimentCreate(
        name=name,
        maze_id=maze_id,
        maze_definition=maze_definition,
        algorithms=algorithms,
        random_seeds=seeds,
        evaluation_episodes=eval_episodes,
    )
    exp = ExperimentService.create_experiment(db, req)
    return ExperimentService.execute_experiment(db, exp.id)


def compute_multiseed_curve(run) -> List[Dict[str, Any]]:
    """Computes genuine episode-aligned mean +/- std curves across all seeds."""
    seed_artifacts = run.seed_artifacts or {}
    by_episode: Dict[int, List[float]] = {}

    for seed_key, art in seed_artifacts.items():
        for pt in art.get("training_history") or []:
            ep = int(pt["episode"])
            by_episode.setdefault(ep, []).append(float(pt["cumulative_reward"]))

    # Fallback to TrainingHistoryModel rows if needed
    if not by_episode and run.training_history:
        for h in run.training_history:
            by_episode.setdefault(int(h.episode), []).append(float(h.cumulative_reward))

    curve = []
    for ep in sorted(by_episode.keys()):
        vals = by_episode[ep]
        curve.append({
            "episode": ep,
            "reward": round(float(np.mean(vals)), 2),
            "reward_std": round(float(np.std(vals)), 2),
            "num_seeds": len(vals),
        })
    return curve


def extract_run_summary(run, label: str) -> Dict[str, Any]:
    ev = run.evaluation_result
    stats = (ev.result_statistics or {}) if ev else {}
    return {
        "run_id": run.id,
        "algorithm": run.algorithm_identifier,
        "label": label,
        "hyperparameters": run.algorithm_configuration,
        "seeds": stats.get("seeds", []),
        "representative_seed": stats.get("representative_seed"),
        "success_rate": ev.success_rate if ev else 0.0,
        "path_length": ev.average_path_length if ev else 0.0,
        "path_std": stats.get("std_path_length", 0.0),
        "return": ev.average_cumulative_reward if ev else 0.0,
        "return_std": stats.get("std_reward", 0.0),
        "collision_rate": ev.collision_rate if ev else 0.0,
        "collision_std": stats.get("std_collision_rate", 0.0),
        "duration": run.planning_or_training_duration or 0.0,
        "duration_std": stats.get("std_duration", 0.0),
        "training_history": compute_multiseed_curve(run),
    }


def save_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


def save_csv(path: Path, headers: List[str], rows: List[List[Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(headers)
        writer.writerows(rows)


def plot_learning_curves(
    path: Path,
    title: str,
    subtitle: str,
    series: List[Tuple[str, List[Dict[str, Any]]]],
) -> None:
    plt.figure(figsize=(9.5, 5.2), dpi=160)
    colors = ["#0891b2", "#ea580c", "#16a34a", "#7c3aed", "#db2777", "#2563eb"]
    for idx, (label, hist) in enumerate(series):
        if not hist:
            continue
        eps = [pt["episode"] for pt in hist]
        means = np.array([pt["reward"] for pt in hist], dtype=float)
        stds = np.array([pt.get("reward_std", 0.0) for pt in hist], dtype=float)
        color = colors[idx % len(colors)]
        plt.plot(eps, means, label=label, color=color, linewidth=1.9)
        if np.any(stds > 0):
            plt.fill_between(eps, means - stds, means + stds, color=color, alpha=0.14)

    plt.title(f"{title}\n{subtitle}", fontsize=11, fontweight="bold")
    plt.xlabel("Training Episode", fontsize=10)
    plt.ylabel("Cumulative Return (Mean ± Std)", fontsize=10)
    plt.grid(True, linestyle="--", alpha=0.35)
    plt.legend(fontsize=8.5, loc="lower right")
    plt.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(path)
    plt.close()


def plot_grouped_comparison(
    path: Path,
    title: str,
    subtitle: str,
    labels: List[str],
    returns: List[float],
    return_stds: List[float],
    lengths: List[float],
    length_stds: List[float],
) -> None:
    x = np.arange(len(labels))
    width = 0.36
    fig, ax1 = plt.subplots(figsize=(9.5, 5.0), dpi=160)
    ax2 = ax1.twinx()

    b1 = ax1.bar(x - width / 2, returns, width, yerr=return_stds, capsize=4, label="Cumulative Return", color="#06b6d4", alpha=0.9)
    b2 = ax2.bar(x + width / 2, lengths, width, yerr=length_stds, capsize=4, label="Path Length (steps)", color="#6366f1", alpha=0.88)

    ax1.set_xticks(x)
    ax1.set_xticklabels(labels, fontsize=9)
    ax1.set_ylabel("Cumulative Return", color="#0891b2", fontsize=10)
    ax2.set_ylabel("Path Length (steps)", color="#4f46e5", fontsize=10)
    ax1.set_title(f"{title}\n{subtitle}", fontsize=11, fontweight="bold")
    ax1.grid(True, axis="y", linestyle="--", alpha=0.3)

    lines = [b1, b2]
    ax1.legend(lines, ["Cumulative Return", "Path Length (steps)"], loc="upper right", fontsize=8.5)
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path)
    plt.close(fig)


def execute_all(
    output_dir: Path,
    seeds: List[int],
    eval_episodes: int,
    smoke: bool = False,
) -> Dict[str, Any]:
    if not smoke:
        backup = backup_existing_results(output_dir)
        if backup:
            print(f"[Backup] Preserved historical results at: {backup}")

    if smoke:
        cache_dir = BACKEND_DIR / ".pytest_cache"
        cache_dir.mkdir(parents=True, exist_ok=True)
        tmpdir = tempfile.TemporaryDirectory(dir=str(cache_dir))
        engine = create_engine(f"sqlite:///{Path(tmpdir.name) / 'smoke.db'}", connect_args={"check_same_thread": False})
        Base.metadata.create_all(bind=engine)
        SessionMaker = sessionmaker(autocommit=False, autoflush=False, bind=engine)
        db = SessionMaker()
        # Seed mazes in isolated smoke DB
        from app.core.maze_validator import MazeGenerator
        db.add(MazeModel(
            name="AI630 Benchmark 8x8",
            rows=8, columns=8, start_position=[0, 0], goal_position=[7, 7],
            obstacles=[[1, 2], [2, 2], [3, 2], [4, 5], [5, 5], [6, 5], [2, 4], [3, 4]],
            movement_dynamics={"intended_prob": 0.8, "slip_left_prob": 0.1, "slip_right_prob": 0.1},
            rewards={"step_reward": -1.0, "goal_reward": 100.0, "collision_penalty": -10.0},
        ))
        for p_name, title in [("simple", "Simple Corridor 8x8"), ("complex", "Complex Serpentine 8x8")]:
            g = MazeGenerator.generate(p_name, 8, 8, seed=42)
            db.add(MazeModel(
                name=title, rows=g["rows"], columns=g["columns"],
                start_position=g["start_position"], goal_position=g["goal_position"],
                obstacles=g["obstacles"], movement_dynamics=g["movement_dynamics"], rewards=g["rewards"],
            ))
        db.commit()
    else:
        tmpdir = None
        db = SessionLocal()

    ep_scale = 0.08 if smoke else 1.0
    def eps(n: int) -> int:
        return max(15, int(round(n * ep_scale)))

    master_rows: List[List[Any]] = []
    manifest: Dict[str, Any] = {
        "executed_at_utc": datetime.now(timezone.utc).isoformat(),
        "smoke_test": smoke,
        "seeds": seeds,
        "evaluation_episodes": eval_episodes,
        "experiments": {},
    }

    try:
        mazes = get_or_create_benchmark_mazes(db)
        seed_label = f"Averaged Across Seeds {seeds} | {eval_episodes} Eval Episodes"

        # ------------------------------------------------------------------
        # EXPERIMENT A: Planning vs. Learning
        # ------------------------------------------------------------------
        print("[Exp A] Running Planning vs. Learning...")
        exp_a = run_and_collect(
            db,
            name="Official Experiment A — Planning vs Learning Benchmark",
            maze_id=mazes["benchmark"].id,
            algorithms=[
                AlgorithmConfigRequest(algorithm_id="value_iteration", parameters={"gamma": 0.95, "theta": 1e-4}),
                AlgorithmConfigRequest(algorithm_id="policy_iteration", parameters={"gamma": 0.95, "theta_eval": 1e-4}),
                AlgorithmConfigRequest(algorithm_id="q_learning", parameters={"alpha": 0.1, "gamma": 0.95, "epsilon": 0.3, "episodes": eps(400)}),
                AlgorithmConfigRequest(algorithm_id="sarsa", parameters={"alpha": 0.1, "gamma": 0.95, "epsilon": 0.3, "episodes": eps(400)}),
            ],
            seeds=seeds,
            eval_episodes=eval_episodes,
        )
        labels_a = ["Value Iteration", "Policy Iteration", "Q-Learning", "SARSA"]
        paradigms_a = ["Model-Based DP", "Model-Based DP", "Model-Free TD", "Model-Free TD"]
        runs_a = [extract_run_summary(r, lbl) for r, lbl in zip(exp_a.runs, labels_a)]
        save_json(output_dir / "experiment_A" / "EXP_A_complete.json", {
            "id": exp_a.id, "name": exp_a.name, "seeds": seeds, "evaluation_episodes": eval_episodes, "runs": runs_a,
        })
        save_csv(
            output_dir / "experiment_A" / "EXP_A_metrics.csv",
            ["Algorithm", "Paradigm", "Success Rate (%)", "Avg Path Length (steps)", "Avg Cumulative Return", "Collision Rate (%)", "Duration (s)"],
            [[r["algorithm"], p, r["success_rate"], f"{r['path_length']:.2f} ± {r['path_std']:.2f}",
              f"{r['return']:.2f} ± {r['return_std']:.2f}", f"{r['collision_rate']:.2f}%", f"{r['duration']:.4f}"]
             for r, p in zip(runs_a, paradigms_a)],
        )
        for r in runs_a:
            master_rows.append(["EXP_A", r["algorithm"], "Default (8x8)", r["success_rate"], f"{r['path_length']:.2f}", f"{r['path_std']:.2f}", f"{r['return']:.2f}", f"{r['return_std']:.2f}", f"{r['collision_rate']:.2f}", f"{r['duration']:.4f}"])
        plot_learning_curves(
            output_dir / "experiment_A" / "EXP_A_learning_curves.png",
            "Experiment A: Model-Free TD Learning Curves",
            f"8x8 Benchmark | α=0.1, γ=0.95, ε=0.3 (decay) | {seed_label}",
            [(r["label"], r["training_history"]) for r in runs_a if r["training_history"]],
        )
        plot_grouped_comparison(
            output_dir / "experiment_A" / "EXP_A_metrics_comparison.png",
            "Experiment A: Performance & Path Efficiency (Mean ± Std)",
            seed_label,
            [r["label"] for r in runs_a],
            [r["return"] for r in runs_a], [r["return_std"] for r in runs_a],
            [r["path_length"] for r in runs_a], [r["path_std"] for r in runs_a],
        )
        manifest["experiments"]["EXP_A"] = exp_a.id

        # ------------------------------------------------------------------
        # EXPERIMENT B: Exploration Strategies
        # ------------------------------------------------------------------
        print("[Exp B] Running Exploration Strategies...")
        exp_b = run_and_collect(
            db,
            name="Official Experiment B — Exploration Strategies (Epsilon Sensitivity)",
            maze_id=mazes["benchmark"].id,
            algorithms=[
                AlgorithmConfigRequest(algorithm_id="q_learning", parameters={"alpha": 0.1, "gamma": 0.95, "epsilon": 0.9, "is_decaying": False, "episodes": eps(350)}),
                AlgorithmConfigRequest(algorithm_id="q_learning", parameters={"alpha": 0.1, "gamma": 0.95, "epsilon": 0.3, "is_decaying": False, "episodes": eps(350)}),
                AlgorithmConfigRequest(algorithm_id="q_learning", parameters={"alpha": 0.1, "gamma": 0.95, "epsilon": 0.05, "is_decaying": False, "episodes": eps(350)}),
                AlgorithmConfigRequest(algorithm_id="q_learning", parameters={"alpha": 0.1, "gamma": 0.95, "epsilon": 1.0, "is_decaying": True, "epsilon_decay": 0.99, "episodes": eps(350)}),
            ],
            seeds=seeds,
            eval_episodes=eval_episodes,
        )
        labels_b = ["eps=0.90 (High)", "eps=0.30 (Balanced)", "eps=0.05 (Low)", "Decaying (1.0 -> 0.05)"]
        runs_b = [extract_run_summary(r, lbl) for r, lbl in zip(exp_b.runs, labels_b)]
        save_json(output_dir / "experiment_B" / "EXP_B_complete.json", {
            "id": exp_b.id, "name": exp_b.name, "seeds": seeds, "evaluation_episodes": eval_episodes, "runs": runs_b,
        })
        save_csv(
            output_dir / "experiment_B" / "EXP_B_metrics.csv",
            ["Exploration Strategy", "Success Rate (%)", "Avg Path Length (steps)", "Avg Cumulative Return", "Collision Rate (%)", "Training Duration (s)"],
            [[r["label"], r["success_rate"], f"{r['path_length']:.2f} ± {r['path_std']:.2f}",
              f"{r['return']:.2f} ± {r['return_std']:.2f}", f"{r['collision_rate']:.2f}%", f"{r['duration']:.4f}"]
             for r in runs_b],
        )
        for r in runs_b:
            master_rows.append(["EXP_B", r["algorithm"], r["label"], r["success_rate"], f"{r['path_length']:.2f}", f"{r['path_std']:.2f}", f"{r['return']:.2f}", f"{r['return_std']:.2f}", f"{r['collision_rate']:.2f}", f"{r['duration']:.4f}"])
        plot_learning_curves(
            output_dir / "experiment_B" / "EXP_B_learning_curves.png",
            "Experiment B: Exploration Schedules Learning Curves",
            f"Q-Learning (α=0.1, γ=0.95) | {seed_label}",
            [(r["label"], r["training_history"]) for r in runs_b],
        )
        plot_grouped_comparison(
            output_dir / "experiment_B" / "EXP_B_metrics_comparison.png",
            "Experiment B: Exploration Strategy Performance",
            seed_label,
            ["ε=0.90", "ε=0.30", "ε=0.05", "Decay"],
            [r["return"] for r in runs_b], [r["return_std"] for r in runs_b],
            [r["path_length"] for r in runs_b], [r["path_std"] for r in runs_b],
        )
        manifest["experiments"]["EXP_B"] = exp_b.id

        # ------------------------------------------------------------------
        # EXPERIMENT C: Simple vs. Complex + Deterministic vs. Stochastic
        # ------------------------------------------------------------------
        print("[Exp C] Running Simple vs Complex and Deterministic vs Stochastic...")
        algos_c = [
            AlgorithmConfigRequest(algorithm_id="value_iteration", parameters={"gamma": 0.95, "theta": 1e-4}),
            AlgorithmConfigRequest(algorithm_id="policy_iteration", parameters={"gamma": 0.95, "theta_eval": 1e-4}),
            AlgorithmConfigRequest(algorithm_id="q_learning", parameters={"alpha": 0.15, "gamma": 0.95, "epsilon": 0.3, "episodes": eps(350)}),
            AlgorithmConfigRequest(algorithm_id="sarsa", parameters={"alpha": 0.15, "gamma": 0.95, "epsilon": 0.3, "episodes": eps(350)}),
        ]
        exp_c1 = run_and_collect(db, "Official Experiment C1 — Simple Corridor (Stochastic 0.8)", algos_c, seeds, eval_episodes, maze_id=mazes["simple"].id)
        exp_c2 = run_and_collect(db, "Official Experiment C2 — Complex Serpentine (Stochastic 0.8)", algos_c, seeds, eval_episodes, maze_id=mazes["complex"].id)
        exp_c3_det = run_and_collect(
            db,
            name="Official Experiment C3 — Complex Serpentine (Deterministic 1.0)",
            maze_definition={
                "name": "Complex Serpentine Deterministic (8x8)",
                "rows": mazes["complex"].rows,
                "columns": mazes["complex"].columns,
                "start_position": mazes["complex"].start_position,
                "goal_position": mazes["complex"].goal_position,
                "obstacles": mazes["complex"].obstacles,
                "movement_dynamics": {"intended_prob": 1.0, "slip_left_prob": 0.0, "slip_right_prob": 0.0},
                "rewards": mazes["complex"].rewards,
            },
            algorithms=algos_c,
            seeds=seeds,
            eval_episodes=eval_episodes,
        )

        labels_c = ["Value Iteration", "Policy Iteration", "Q-Learning", "SARSA"]
        runs_c1 = [extract_run_summary(r, lbl) for r, lbl in zip(exp_c1.runs, labels_c)]
        runs_c2 = [extract_run_summary(r, lbl) for r, lbl in zip(exp_c2.runs, labels_c)]
        runs_c3 = [extract_run_summary(r, lbl) for r, lbl in zip(exp_c3_det.runs, labels_c)]

        save_json(output_dir / "experiment_C" / "EXP_C_complete.json", {
            "seeds": seeds,
            "evaluation_episodes": eval_episodes,
            "simple_maze": {"id": exp_c1.id, "dynamics": "stochastic_0.8", "runs": runs_c1},
            "complex_maze": {"id": exp_c2.id, "dynamics": "stochastic_0.8", "runs": runs_c2},
            "complex_deterministic": {"id": exp_c3_det.id, "dynamics": "deterministic_1.0", "runs": runs_c3},
        })

        c_rows = []
        for env_name, obst_cnt, dyn_name, run_list in [
            ("Simple Corridor", 4, "Stochastic (0.8)", runs_c1),
            ("Complex Serpentine", 18, "Stochastic (0.8)", runs_c2),
            ("Complex Serpentine", 18, "Deterministic (1.0)", runs_c3),
        ]:
            for r in run_list:
                c_rows.append([
                    env_name, obst_cnt, dyn_name, r["algorithm"], r["success_rate"],
                    f"{r['path_length']:.2f} ± {r['path_std']:.2f}",
                    f"{r['return']:.2f} ± {r['return_std']:.2f}",
                    f"{r['collision_rate']:.2f}%", f"{r['duration']:.4f}",
                ])
                master_rows.append([
                    "EXP_C", r["algorithm"], f"{env_name} ({dyn_name})", r["success_rate"],
                    f"{r['path_length']:.2f}", f"{r['path_std']:.2f}",
                    f"{r['return']:.2f}", f"{r['return_std']:.2f}",
                    f"{r['collision_rate']:.2f}", f"{r['duration']:.4f}",
                ])
        save_csv(
            output_dir / "experiment_C" / "EXP_C_metrics.csv",
            ["Environment", "Obstacles", "Dynamics", "Algorithm", "Success Rate (%)", "Avg Path Length (steps)", "Avg Cumulative Return", "Collision Rate (%)", "Duration (s)"],
            c_rows,
        )
        # Plot BOTH Q-Learning AND SARSA across Simple vs Complex
        plot_learning_curves(
            output_dir / "experiment_C" / "EXP_C_learning_curves.png",
            "Experiment C: Q-Learning & SARSA in Simple vs. Complex Mazes",
            f"Stochastic Slip (0.8/0.1/0.1) | {seed_label}",
            [
                ("Q-Learning (Simple Corridor)", runs_c1[2]["training_history"]),
                ("SARSA (Simple Corridor)", runs_c1[3]["training_history"]),
                ("Q-Learning (Complex Serpentine)", runs_c2[2]["training_history"]),
                ("SARSA (Complex Serpentine)", runs_c2[3]["training_history"]),
            ],
        )
        # Plot path length comparison (Simple vs Complex)
        x = np.arange(len(labels_c))
        w = 0.27
        plt.figure(figsize=(9.5, 5.0), dpi=160)
        plt.bar(x - w, [r["path_length"] for r in runs_c1], w, yerr=[r["path_std"] for r in runs_c1], capsize=3, label="Simple Corridor (Stoch 0.8)", color="#10b981")
        plt.bar(x, [r["path_length"] for r in runs_c3], w, yerr=[r["path_std"] for r in runs_c3], capsize=3, label="Complex Serpentine (Det 1.0)", color="#3b82f6")
        plt.bar(x + w, [r["path_length"] for r in runs_c2], w, yerr=[r["path_std"] for r in runs_c2], capsize=3, label="Complex Serpentine (Stoch 0.8)", color="#ef4444")
        plt.xticks(x, labels_c, fontsize=9)
        plt.ylabel("Average Path Length (steps)")
        plt.title(f"Experiment C: Obstacle Complexity & Stochasticity Impact\n{seed_label}", fontsize=11, fontweight="bold")
        plt.legend(fontsize=8.5)
        plt.grid(True, axis="y", linestyle="--", alpha=0.3)
        plt.tight_layout()
        plt.savefig(output_dir / "experiment_C" / "EXP_C_metrics_comparison.png")
        plt.close()
        manifest["experiments"]["EXP_C1"] = exp_c1.id
        manifest["experiments"]["EXP_C2"] = exp_c2.id
        manifest["experiments"]["EXP_C3_DET"] = exp_c3_det.id

        # ------------------------------------------------------------------
        # EXPERIMENT D: Dyna-Q vs Q-Learning & Monte Carlo
        # ------------------------------------------------------------------
        print("[Exp D] Running Dyna-Q Sample Efficiency...")
        exp_d = run_and_collect(
            db,
            name="Official Experiment D — Dyna-Q vs Q-Learning Sample Efficiency",
            maze_id=mazes["benchmark"].id,
            algorithms=[
                AlgorithmConfigRequest(algorithm_id="q_learning", parameters={"alpha": 0.15, "gamma": 0.95, "epsilon": 0.4, "episodes": eps(250)}),
                AlgorithmConfigRequest(algorithm_id="dyna_q", parameters={"alpha": 0.15, "gamma": 0.95, "epsilon": 0.4, "planning_steps": 5, "episodes": eps(250)}),
                AlgorithmConfigRequest(algorithm_id="dyna_q", parameters={"alpha": 0.15, "gamma": 0.95, "epsilon": 0.4, "planning_steps": 10, "episodes": eps(250)}),
                AlgorithmConfigRequest(algorithm_id="monte_carlo", parameters={"alpha": 0.08, "gamma": 0.95, "epsilon": 0.4, "episodes": eps(250)}),
            ],
            seeds=seeds,
            eval_episodes=eval_episodes,
        )
        labels_d = ["Q-Learning (k=0)", "Dyna-Q (k=5 steps)", "Dyna-Q (k=10 steps)", "Monte Carlo"]
        sweeps_d = [0, 5, 10, 0]
        runs_d = [extract_run_summary(r, lbl) for r, lbl in zip(exp_d.runs, labels_d)]
        save_json(output_dir / "experiment_D" / "EXP_D_complete.json", {
            "id": exp_d.id, "name": exp_d.name, "seeds": seeds, "evaluation_episodes": eval_episodes, "runs": runs_d,
        })
        save_csv(
            output_dir / "experiment_D" / "EXP_D_metrics.csv",
            ["Algorithm / Model", "Planning Sweeps", "Success Rate (%)", "Avg Path Length (steps)", "Avg Cumulative Return", "Collision Rate (%)", "Duration (s)"],
            [[r["label"], k, r["success_rate"], f"{r['path_length']:.2f} ± {r['path_std']:.2f}",
              f"{r['return']:.2f} ± {r['return_std']:.2f}", f"{r['collision_rate']:.2f}%", f"{r['duration']:.4f}"]
             for r, k in zip(runs_d, sweeps_d)],
        )
        for r in runs_d:
            master_rows.append(["EXP_D", r["algorithm"], r["label"], r["success_rate"], f"{r['path_length']:.2f}", f"{r['path_std']:.2f}", f"{r['return']:.2f}", f"{r['return_std']:.2f}", f"{r['collision_rate']:.2f}", f"{r['duration']:.4f}"])
        plot_learning_curves(
            output_dir / "experiment_D" / "EXP_D_learning_curves.png",
            "Experiment D: Dyna-Q Sample Efficiency vs. Model-Free Baselines",
            f"8x8 Benchmark | ε=0.4, γ=0.95 | {seed_label}",
            [(r["label"], r["training_history"]) for r in runs_d],
        )
        plot_grouped_comparison(
            output_dir / "experiment_D" / "EXP_D_metrics_comparison.png",
            "Experiment D: Dyna-Q vs. Q-Learning & Monte Carlo",
            seed_label,
            ["QL (k=0)", "Dyna-Q (k=5)", "Dyna-Q (k=10)", "Monte Carlo"],
            [r["return"] for r in runs_d], [r["return_std"] for r in runs_d],
            [r["path_length"] for r in runs_d], [r["path_std"] for r in runs_d],
        )
        manifest["experiments"]["EXP_D"] = exp_d.id

        # ------------------------------------------------------------------
        # SENSITIVITY: Learning Rate (Alpha) & Discount Factor (Gamma)
        # ------------------------------------------------------------------
        print("[Sensitivity] Running Alpha and Gamma sweeps...")
        alphas = [0.02, 0.05, 0.10, 0.20, 0.50]
        exp_alpha = run_and_collect(
            db,
            name="Controlled Sensitivity Analysis — Learning Rate (Alpha) Sweep",
            maze_id=mazes["benchmark"].id,
            algorithms=[
                AlgorithmConfigRequest(algorithm_id="q_learning", parameters={"alpha": a, "gamma": 0.95, "epsilon": 0.3, "episodes": eps(350)})
                for a in alphas
            ],
            seeds=seeds,
            eval_episodes=eval_episodes,
        )
        runs_alpha = [extract_run_summary(r, f"alpha={a}") for r, a in zip(exp_alpha.runs, alphas)]
        save_csv(
            output_dir / "sensitivity_analysis" / "ALPHA_SENSITIVITY_metrics.csv",
            ["Learning Rate (alpha)", "Success Rate (%)", "Avg Path Length (steps)", "Avg Cumulative Return", "Collision Rate (%)", "Training Duration (s)"],
            [[r["label"], r["success_rate"], f"{r['path_length']:.2f} ± {r['path_std']:.2f}",
              f"{r['return']:.2f} ± {r['return_std']:.2f}", f"{r['collision_rate']:.2f}%", f"{r['duration']:.4f}"]
             for r in runs_alpha],
        )
        for r in runs_alpha:
            master_rows.append(["ALPHA_SENSITIVITY", r["algorithm"], r["label"], r["success_rate"], f"{r['path_length']:.2f}", f"{r['path_std']:.2f}", f"{r['return']:.2f}", f"{r['return_std']:.2f}", f"{r['collision_rate']:.2f}", f"{r['duration']:.4f}"])
        plot_learning_curves(
            output_dir / "sensitivity_analysis" / "ALPHA_SENSITIVITY_curves.png",
            "Learning Rate (α) Sensitivity Learning Curves",
            f"Q-Learning (γ=0.95, ε=0.30) | {seed_label}",
            [(r["label"], r["training_history"]) for r in runs_alpha],
        )
        plt.figure(figsize=(8.5, 4.5), dpi=160)
        plt.errorbar(alphas, [r["return"] for r in runs_alpha], yerr=[r["return_std"] for r in runs_alpha], marker="o", capsize=4, color="#db2777", linewidth=2)
        plt.title(f"Learning Rate Sensitivity: Final Return vs. α\nQ-Learning (γ=0.95, ε=0.30) | {seed_label}", fontsize=11, fontweight="bold")
        plt.xlabel("Learning Rate (α)")
        plt.ylabel("Average Cumulative Return")
        plt.grid(True, linestyle="--", alpha=0.35)
        plt.tight_layout()
        plt.savefig(output_dir / "sensitivity_analysis" / "ALPHA_SENSITIVITY_comparison.png")
        plt.close()
        manifest["experiments"]["ALPHA_SENSITIVITY"] = exp_alpha.id

        gammas_vi = [0.70, 0.85, 0.95, 0.99]
        exp_gamma = run_and_collect(
            db,
            name="Controlled Sensitivity Analysis — Discount Factor (Gamma) Sweep",
            maze_id=mazes["benchmark"].id,
            algorithms=[
                *[AlgorithmConfigRequest(algorithm_id="value_iteration", parameters={"gamma": g, "theta": 1e-4}) for g in gammas_vi],
                AlgorithmConfigRequest(algorithm_id="q_learning", parameters={"alpha": 0.10, "gamma": 0.70, "epsilon": 0.3, "episodes": eps(350)}),
                AlgorithmConfigRequest(algorithm_id="q_learning", parameters={"alpha": 0.10, "gamma": 0.95, "epsilon": 0.3, "episodes": eps(350)}),
            ],
            seeds=seeds,
            eval_episodes=eval_episodes,
        )
        labels_g = [f"gamma={g}" for g in gammas_vi] + ["gamma=0.7", "gamma=0.95"]
        runs_gamma = [extract_run_summary(r, lbl) for r, lbl in zip(exp_gamma.runs, labels_g)]
        save_csv(
            output_dir / "sensitivity_analysis" / "GAMMA_SENSITIVITY_metrics.csv",
            ["Algorithm", "Discount Factor (gamma)", "Success Rate (%)", "Avg Path Length (steps)", "Avg Cumulative Return", "Collision Rate (%)", "Duration (s)"],
            [[r["algorithm"], r["label"], r["success_rate"], f"{r['path_length']:.2f} ± {r['path_std']:.2f}",
              f"{r['return']:.2f} ± {r['return_std']:.2f}", f"{r['collision_rate']:.2f}%", f"{r['duration']:.4f}"]
             for r in runs_gamma],
        )
        for r in runs_gamma:
            master_rows.append(["GAMMA_SENSITIVITY", r["algorithm"], r["label"], r["success_rate"], f"{r['path_length']:.2f}", f"{r['path_std']:.2f}", f"{r['return']:.2f}", f"{r['return_std']:.2f}", f"{r['collision_rate']:.2f}", f"{r['duration']:.4f}"])
        plt.figure(figsize=(8.5, 4.5), dpi=160)
        vi_runs_g = runs_gamma[:4]
        plt.errorbar(gammas_vi, [r["path_length"] for r in vi_runs_g], yerr=[r["path_std"] for r in vi_runs_g], marker="s", capsize=4, color="#2563eb", linewidth=2, label="Value Iteration Path Length")
        plt.title(f"Discount Factor Sensitivity: Path Horizon vs. γ\n{seed_label}", fontsize=11, fontweight="bold")
        plt.xlabel("Discount Factor (γ)")
        plt.ylabel("Average Trajectory Path Length (steps)")
        plt.legend(fontsize=8.5)
        plt.grid(True, linestyle="--", alpha=0.35)
        plt.tight_layout()
        plt.savefig(output_dir / "sensitivity_analysis" / "GAMMA_SENSITIVITY_comparison.png")
        plt.close()
        manifest["experiments"]["GAMMA_SENSITIVITY"] = exp_gamma.id

        save_csv(
            output_dir / "MASTER_EXPERIMENTS_SUMMARY.csv",
            ["Experiment", "Algorithm", "Configuration", "Success Rate (%)", "Path Length (mean)", "Path Length (std)", "Return (mean)", "Return (std)", "Collision Rate (%)", "Duration (s)"],
            master_rows,
        )
        save_json(output_dir / "run_manifest.json", manifest)
        print(f"[DONE] Generated all CSV, JSON, and PNG artifacts in: {output_dir}")
        return manifest
    finally:
        db.close()
        if tmpdir is not None:
            engine.dispose()
            tmpdir.cleanup()


def main():
    parser = argparse.ArgumentParser(description="Execute AI630 official experiments and generate artifacts.")
    parser.add_argument("--smoke-test", action="store_true", help="Run fast isolated smoke test into experimental_results/smoke_test")
    parser.add_argument("--output-dir", type=str, default=None, help="Override output directory path")
    args = parser.parse_args()

    if args.smoke_test:
        out = Path(args.output_dir) if args.output_dir else (PROJECT_ROOT / "experimental_results" / "smoke_test")
        execute_all(out, seeds=[42, 123], eval_episodes=10, smoke=True)
    else:
        out = Path(args.output_dir) if args.output_dir else (PROJECT_ROOT / "experimental_results")
        execute_all(out, seeds=OFFICIAL_SEEDS, eval_episodes=EVAL_EPISODES, smoke=False)


if __name__ == "__main__":
    main()
