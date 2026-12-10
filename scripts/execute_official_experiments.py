import os
import sys
import json
import csv
import matplotlib.pyplot as plt
import numpy as np

# Ensure backend directory is in sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "backend")))

from app.persistence.database import SessionLocal
from app.schemas.experiment import ExperimentCreate, AlgorithmConfigRequest
from app.services.experiment_service import ExperimentService

DOCS_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "docs"))
OUTPUT_DIR = os.path.join(DOCS_DIR, "experiments_data")
PLOTS_DIR = os.path.join(OUTPUT_DIR, "plots")
os.makedirs(PLOTS_DIR, exist_ok=True)

OFFICIAL_SEEDS = [42, 123, 999]

def run_all_official_and_sensitivity_experiments():
    db = SessionLocal()
    print("=" * 70)
    print("EXECUTING OFFICIAL AI630 ACADEMIC EXPERIMENTS (A, B, C, D) & SENSITIVITIES")
    print(f"Random Seeds: {OFFICIAL_SEEDS} (Multi-Seed Repetition & Statistical Aggregation)")
    print("=" * 70)

    # ----------------------------------------------------
    # EXPERIMENT A: Planning vs Learning Benchmark
    # ----------------------------------------------------
    print("\n[Executing Experiment A] Planning vs Learning on identical 8x8 grid...")
    exp_a_req = ExperimentCreate(
        name="Official Experiment A — Planning vs Learning Benchmark",
        maze_id=1,  # AI630 Benchmark 8x8
        algorithms=[
            AlgorithmConfigRequest(algorithm_id="value_iteration", parameters={"gamma": 0.95, "theta": 1e-4}),
            AlgorithmConfigRequest(algorithm_id="policy_iteration", parameters={"gamma": 0.95, "theta_eval": 1e-4}),
            AlgorithmConfigRequest(algorithm_id="q_learning", parameters={"alpha": 0.1, "gamma": 0.95, "epsilon": 0.3, "episodes": 400}),
            AlgorithmConfigRequest(algorithm_id="sarsa", parameters={"alpha": 0.1, "gamma": 0.95, "epsilon": 0.3, "episodes": 400}),
        ],
        random_seeds=OFFICIAL_SEEDS,
        evaluation_episodes=50,
    )
    exp_a = ExperimentService.create_experiment(db, exp_a_req)
    exp_a = ExperimentService.execute_experiment(db, exp_a.id)
    exp_a_id = exp_a.id
    print(f"  [DONE] Experiment A finished (ID #{exp_a_id})")

    # ----------------------------------------------------
    # EXPERIMENT B: Exploration Strategies (Epsilon Sensitivity)
    # ----------------------------------------------------
    print("\n[Executing Experiment B] Exploration Strategies: eps=0.9, 0.3, 0.05, and decaying...")
    exp_b_req = ExperimentCreate(
        name="Official Experiment B — Exploration Strategies (Epsilon Sensitivity)",
        maze_id=1,  # AI630 Benchmark 8x8
        algorithms=[
            AlgorithmConfigRequest(algorithm_id="q_learning", parameters={"alpha": 0.1, "gamma": 0.95, "epsilon": 0.9, "is_decaying": False, "episodes": 350}),
            AlgorithmConfigRequest(algorithm_id="q_learning", parameters={"alpha": 0.1, "gamma": 0.95, "epsilon": 0.3, "is_decaying": False, "episodes": 350}),
            AlgorithmConfigRequest(algorithm_id="q_learning", parameters={"alpha": 0.1, "gamma": 0.95, "epsilon": 0.05, "is_decaying": False, "episodes": 350}),
            AlgorithmConfigRequest(algorithm_id="q_learning", parameters={"alpha": 0.1, "gamma": 0.95, "epsilon": 1.0, "is_decaying": True, "epsilon_decay": 0.99, "episodes": 350}),
        ],
        random_seeds=OFFICIAL_SEEDS,
        evaluation_episodes=50,
    )
    exp_b = ExperimentService.create_experiment(db, exp_b_req)
    exp_b = ExperimentService.execute_experiment(db, exp_b.id)
    exp_b_id = exp_b.id
    print(f"  [DONE] Experiment B finished (ID #{exp_b_id})")

    # ----------------------------------------------------
    # EXPERIMENT C1: Environment Complexity - Simple Maze
    # ----------------------------------------------------
    print("\n[Executing Experiment C1] Environment Complexity: Simple Corridor Maze (8x8)...")
    exp_c1_req = ExperimentCreate(
        name="Official Experiment C1 — Environment Complexity: Simple Corridor (8x8)",
        maze_id=2,  # Simple Corridor 8x8
        algorithms=[
            AlgorithmConfigRequest(algorithm_id="value_iteration", parameters={"gamma": 0.95, "theta": 1e-4}),
            AlgorithmConfigRequest(algorithm_id="policy_iteration", parameters={"gamma": 0.95, "theta_eval": 1e-4}),
            AlgorithmConfigRequest(algorithm_id="q_learning", parameters={"alpha": 0.15, "gamma": 0.95, "epsilon": 0.3, "episodes": 350}),
            AlgorithmConfigRequest(algorithm_id="sarsa", parameters={"alpha": 0.15, "gamma": 0.95, "epsilon": 0.3, "episodes": 350}),
        ],
        random_seeds=OFFICIAL_SEEDS,
        evaluation_episodes=50,
    )
    exp_c1 = ExperimentService.create_experiment(db, exp_c1_req)
    exp_c1 = ExperimentService.execute_experiment(db, exp_c1.id)
    exp_c1_id = exp_c1.id
    print(f"  [DONE] Experiment C1 finished (ID #{exp_c1_id})")

    # ----------------------------------------------------
    # EXPERIMENT C2: Environment Complexity - Complex Serpentine Maze
    # ----------------------------------------------------
    print("\n[Executing Experiment C2] Environment Complexity: Complex Serpentine Maze (8x8)...")
    exp_c2_req = ExperimentCreate(
        name="Official Experiment C2 — Environment Complexity: Complex Serpentine (8x8)",
        maze_id=3,  # Complex Serpentine 8x8
        algorithms=[
            AlgorithmConfigRequest(algorithm_id="value_iteration", parameters={"gamma": 0.95, "theta": 1e-4}),
            AlgorithmConfigRequest(algorithm_id="policy_iteration", parameters={"gamma": 0.95, "theta_eval": 1e-4}),
            AlgorithmConfigRequest(algorithm_id="q_learning", parameters={"alpha": 0.15, "gamma": 0.95, "epsilon": 0.3, "episodes": 350}),
            AlgorithmConfigRequest(algorithm_id="sarsa", parameters={"alpha": 0.15, "gamma": 0.95, "epsilon": 0.3, "episodes": 350}),
        ],
        random_seeds=OFFICIAL_SEEDS,
        evaluation_episodes=50,
    )
    exp_c2 = ExperimentService.create_experiment(db, exp_c2_req)
    exp_c2 = ExperimentService.execute_experiment(db, exp_c2.id)
    exp_c2_id = exp_c2.id
    print(f"  [DONE] Experiment C2 finished (ID #{exp_c2_id})")

    # ----------------------------------------------------
    # EXPERIMENT D: Dyna-Q Sample Efficiency vs Q-Learning
    # ----------------------------------------------------
    print("\n[Executing Experiment D] Dyna-Q Sample Efficiency vs standard Q-Learning...")
    exp_d_req = ExperimentCreate(
        name="Official Experiment D — Dyna-Q vs Q-Learning Sample Efficiency",
        maze_id=1,  # AI630 Benchmark 8x8
        algorithms=[
            AlgorithmConfigRequest(algorithm_id="q_learning", parameters={"alpha": 0.15, "gamma": 0.95, "epsilon": 0.4, "episodes": 250}),
            AlgorithmConfigRequest(algorithm_id="dyna_q", parameters={"alpha": 0.15, "gamma": 0.95, "epsilon": 0.4, "planning_steps": 5, "episodes": 250}),
            AlgorithmConfigRequest(algorithm_id="dyna_q", parameters={"alpha": 0.15, "gamma": 0.95, "epsilon": 0.4, "planning_steps": 10, "episodes": 250}),
            AlgorithmConfigRequest(algorithm_id="monte_carlo", parameters={"alpha": 0.08, "gamma": 0.95, "epsilon": 0.4, "episodes": 250}),
        ],
        random_seeds=OFFICIAL_SEEDS,
        evaluation_episodes=50,
    )
    exp_d = ExperimentService.create_experiment(db, exp_d_req)
    exp_d = ExperimentService.execute_experiment(db, exp_d.id)
    exp_d_id = exp_d.id
    print(f"  [DONE] Experiment D finished (ID #{exp_d_id})")

    # ----------------------------------------------------
    # SENSITIVITY EXPERIMENT 1: Learning Rate (alpha) Sweep
    # ----------------------------------------------------
    print("\n[Executing Sensitivity Experiment 1] Controlled Learning Rate (alpha) Sweep...")
    exp_alpha_req = ExperimentCreate(
        name="Controlled Sensitivity Analysis — Learning Rate (Alpha) Sweep",
        maze_id=1,  # AI630 Benchmark 8x8
        algorithms=[
            AlgorithmConfigRequest(algorithm_id="q_learning", parameters={"alpha": 0.02, "gamma": 0.95, "epsilon": 0.3, "episodes": 350}),
            AlgorithmConfigRequest(algorithm_id="q_learning", parameters={"alpha": 0.05, "gamma": 0.95, "epsilon": 0.3, "episodes": 350}),
            AlgorithmConfigRequest(algorithm_id="q_learning", parameters={"alpha": 0.10, "gamma": 0.95, "epsilon": 0.3, "episodes": 350}),
            AlgorithmConfigRequest(algorithm_id="q_learning", parameters={"alpha": 0.20, "gamma": 0.95, "epsilon": 0.3, "episodes": 350}),
            AlgorithmConfigRequest(algorithm_id="q_learning", parameters={"alpha": 0.50, "gamma": 0.95, "epsilon": 0.3, "episodes": 350}),
        ],
        random_seeds=OFFICIAL_SEEDS,
        evaluation_episodes=50,
    )
    exp_alpha = ExperimentService.create_experiment(db, exp_alpha_req)
    exp_alpha = ExperimentService.execute_experiment(db, exp_alpha.id)
    exp_alpha_id = exp_alpha.id
    print(f"  [DONE] Learning Rate Sweep finished (ID #{exp_alpha_id})")

    # ----------------------------------------------------
    # SENSITIVITY EXPERIMENT 2: Discount Factor (gamma) Sweep
    # ----------------------------------------------------
    print("\n[Executing Sensitivity Experiment 2] Controlled Discount Factor (gamma) Sweep...")
    exp_gamma_req = ExperimentCreate(
        name="Controlled Sensitivity Analysis — Discount Factor (Gamma) Sweep",
        maze_id=1,  # AI630 Benchmark 8x8
        algorithms=[
            AlgorithmConfigRequest(algorithm_id="value_iteration", parameters={"gamma": 0.70, "theta": 1e-4}),
            AlgorithmConfigRequest(algorithm_id="value_iteration", parameters={"gamma": 0.85, "theta": 1e-4}),
            AlgorithmConfigRequest(algorithm_id="value_iteration", parameters={"gamma": 0.95, "theta": 1e-4}),
            AlgorithmConfigRequest(algorithm_id="value_iteration", parameters={"gamma": 0.99, "theta": 1e-4}),
            AlgorithmConfigRequest(algorithm_id="q_learning", parameters={"alpha": 0.10, "gamma": 0.70, "epsilon": 0.3, "episodes": 350}),
            AlgorithmConfigRequest(algorithm_id="q_learning", parameters={"alpha": 0.10, "gamma": 0.95, "epsilon": 0.3, "episodes": 350}),
        ],
        random_seeds=OFFICIAL_SEEDS,
        evaluation_episodes=50,
    )
    exp_gamma = ExperimentService.create_experiment(db, exp_gamma_req)
    exp_gamma = ExperimentService.execute_experiment(db, exp_gamma.id)
    exp_gamma_id = exp_gamma.id
    print(f"  [DONE] Discount Factor Sweep finished (ID #{exp_gamma_id})")

    db.close()

    return {
        "exp_a_id": exp_a_id,
        "exp_b_id": exp_b_id,
        "exp_c1_id": exp_c1_id,
        "exp_c2_id": exp_c2_id,
        "exp_d_id": exp_d_id,
        "exp_alpha_id": exp_alpha_id,
        "exp_gamma_id": exp_gamma_id,
    }

if __name__ == "__main__":
    ids = run_all_official_and_sensitivity_experiments()
    print("\n" + "=" * 60)
    print("ALL OFFICIAL & SENSITIVITY EXPERIMENTS COMPLETE!")
    print("Generated Experiment IDs:", ids)
    print("=" * 60)
