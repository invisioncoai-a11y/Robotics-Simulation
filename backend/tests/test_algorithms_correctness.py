import math
from app.core.environment import GridWorldEnv, Action
from app.algorithms.registry import create_algorithm


def _make_corridor_env(seed: int = 42) -> GridWorldEnv:
    """Analytically solvable deterministic 3x3 grid with row 1 & 2 blocked on row 0 corridor:
    (0,0) -> (0,1) -> (0,2)[GOAL]
    With gamma=0.9, step=-1, goal=+100:
      V*(0,2) = 0.0
      V*(0,1) = 100.0
      V*(0,0) = -1.0 + 0.9 * 100.0 = 89.0
    """
    return GridWorldEnv(
        rows=3,
        columns=3,
        start_position=(0, 0),
        goal_position=(0, 2),
        obstacles=[(1, 0), (1, 1), (1, 2), (2, 0), (2, 1), (2, 2)],
        intended_prob=1.0,
        slip_left_prob=0.0,
        slip_right_prob=0.0,
        step_reward=-1.0,
        goal_reward=100.0,
        collision_penalty=-10.0,
        seed=seed,
    )


def test_value_iteration_analytical_bellman_solution():
    env = _make_corridor_env()
    vi = create_algorithm("value_iteration", env, {"gamma": 0.9, "theta": 1e-6})
    diag = vi.train_or_plan()

    assert diag["converged"] is True
    assert math.isclose(vi.value_table[(0, 2)], 0.0, abs_tol=1e-5)
    assert math.isclose(vi.value_table[(0, 1)], 100.0, abs_tol=1e-5)
    assert math.isclose(vi.value_table[(0, 0)], 89.0, abs_tol=1e-5)
    assert vi.policy[(0, 0)] == int(Action.RIGHT)
    assert vi.policy[(0, 1)] == int(Action.RIGHT)

    # Verify intermediate snapshots include values, policy, and deltas
    assert len(diag["snapshots"]) >= 2
    assert diag["snapshots"][0]["iteration"] == 0
    assert "policy" in diag["snapshots"][0]
    assert diag["snapshots"][-1]["is_final"] is True

    ev = vi.evaluate(episodes=10, max_steps=20, seed=100)
    assert ev["success_rate"] == 100.0
    assert ev["average_path_length"] == 2.0
    assert ev["average_cumulative_reward"] == 99.0
    assert ev["collision_rate"] == 0.0


def test_policy_iteration_analytical_bellman_solution():
    env = _make_corridor_env()
    pi = create_algorithm("policy_iteration", env, {"gamma": 0.9, "theta_eval": 1e-6})
    diag = pi.train_or_plan()

    assert diag["policy_stable"] is True
    assert math.isclose(pi.value_table[(0, 0)], 89.0, abs_tol=1e-4)
    assert math.isclose(pi.value_table[(0, 1)], 100.0, abs_tol=1e-4)
    assert pi.policy[(0, 0)] == int(Action.RIGHT)
    assert pi.policy[(0, 1)] == int(Action.RIGHT)
    assert len(diag["convergence_history"]) >= 1
    assert diag["snapshots"][-1]["is_final"] is True


def test_q_learning_and_sarsa_analytical_corridor_and_reproducibility():
    env1 = _make_corridor_env(seed=7)
    env2 = _make_corridor_env(seed=7)

    ql1 = create_algorithm("q_learning", env1, {
        "alpha": 0.2, "gamma": 0.9, "epsilon": 0.3, "episodes": 150, "seed": 7
    })
    ql2 = create_algorithm("q_learning", env2, {
        "alpha": 0.2, "gamma": 0.9, "epsilon": 0.3, "episodes": 150, "seed": 7
    })
    ql1.train_or_plan()
    ql2.train_or_plan()

    assert ql1.policy[(0, 0)] == int(Action.RIGHT)
    assert ql1.policy[(0, 1)] == int(Action.RIGHT)
    assert math.isclose(ql1.q_table[(0, 1)][int(Action.RIGHT)], 100.0, abs_tol=1.0)
    assert math.isclose(ql1.q_table[(0, 0)][int(Action.RIGHT)], 89.0, abs_tol=1.0)
    assert ql1.serialize_q_table() == ql2.serialize_q_table()

    sarsa = create_algorithm("sarsa", _make_corridor_env(seed=7), {
        "alpha": 0.2, "gamma": 0.9, "epsilon": 0.2, "episodes": 200, "is_decaying": True, "seed": 7
    })
    sarsa.train_or_plan()
    assert sarsa.policy[(0, 0)] == int(Action.RIGHT)
    assert sarsa.policy[(0, 1)] == int(Action.RIGHT)
    ev = sarsa.evaluate(episodes=10, max_steps=20, seed=99)
    assert ev["success_rate"] == 100.0


def test_monte_carlo_and_dyna_q_correctness():
    env = _make_corridor_env(seed=42)
    mc = create_algorithm("monte_carlo", env, {
        "alpha": 0.1, "gamma": 0.9, "epsilon": 0.3, "episodes": 200, "seed": 42
    })
    mc.train_or_plan()
    assert mc.policy[(0, 0)] == int(Action.RIGHT)
    assert mc.policy[(0, 1)] == int(Action.RIGHT)

    dyna = create_algorithm("dyna_q", _make_corridor_env(seed=42), {
        "alpha": 0.2, "gamma": 0.9, "epsilon": 0.3, "planning_steps": 5, "episodes": 60, "seed": 42
    })
    dyna.train_or_plan()
    assert dyna.policy[(0, 0)] == int(Action.RIGHT)
    assert dyna.policy[(0, 1)] == int(Action.RIGHT)
    assert dyna.evaluate(episodes=10, max_steps=20, seed=55)["success_rate"] == 100.0


def test_collision_rate_percentage_regression():
    """Verify collision_rate is strictly a percentage in [0, 100], never scaled by 100 twice."""
    env = _make_corridor_env(seed=1)
    vi = create_algorithm("value_iteration", env, {"gamma": 0.9})
    vi.train_or_plan()
    # Force policy at (0,0) to UP (wall collision every step until max_steps=10)
    vi.policy[(0, 0)] = int(Action.UP)
    ev = vi.evaluate(episodes=2, max_steps=10, seed=1)
    assert ev["success_rate"] == 0.0
    assert ev["collision_rate"] == 100.0
    assert ev["average_path_length"] == 10.0


def test_epsilon_decay_and_stochastic_slip_convergence():
    """Verify decaying epsilon reaches min_epsilon floor and stochastic 0.8/0.1/0.1 VI converges."""
    stoch_env = GridWorldEnv(
        rows=4,
        columns=4,
        start_position=(0, 0),
        goal_position=(3, 3),
        obstacles=[(1, 1), (2, 1)],
        intended_prob=0.8,
        slip_left_prob=0.1,
        slip_right_prob=0.1,
        seed=42,
    )
    vi = create_algorithm("value_iteration", stoch_env, {"gamma": 0.95, "theta": 1e-4})
    vi_diag = vi.train_or_plan()
    assert vi_diag["converged"] is True
    assert vi.evaluate(episodes=20, max_steps=100, seed=100)["success_rate"] == 100.0

    ql = create_algorithm("q_learning", stoch_env, {
        "alpha": 0.15, "gamma": 0.95, "epsilon": 1.0, "is_decaying": True,
        "epsilon_decay": 0.9, "min_epsilon": 0.05, "episodes": 80, "seed": 42,
    })
    ql_diag = ql.train_or_plan()
    assert ql_diag["final_epsilon"] >= 0.05
    assert ql_diag["final_epsilon"] < 0.10
