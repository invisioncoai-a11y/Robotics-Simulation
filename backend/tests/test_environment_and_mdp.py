import math
from app.core.environment import GridWorldEnv, Action
from app.core.mdp import MarkovDecisionProcess
from app.core.maze_validator import MazeValidator, MazeGenerator


def test_grid_world_deterministic_transitions_and_rewards():
    env = GridWorldEnv(
        rows=3,
        columns=3,
        start_position=(0, 0),
        goal_position=(0, 2),
        obstacles=[(1, 0), (1, 1), (1, 2)],
        intended_prob=1.0,
        slip_left_prob=0.0,
        slip_right_prob=0.0,
        step_reward=-1.0,
        goal_reward=100.0,
        collision_penalty=-10.0,
        seed=42,
    )
    assert env.reset() == (0, 0)

    # Normal valid step
    next_s, r, done, info = env.step(Action.RIGHT)
    assert next_s == (0, 1)
    assert r == -1.0
    assert done is False
    assert info["collision"] is False

    # Collision with obstacle (1,1) bounces back to (0,1) with -10 penalty
    next_s, r, done, info = env.step(Action.DOWN)
    assert next_s == (0, 1)
    assert r == -10.0
    assert done is False
    assert info["collision"] is True

    # Reach goal (0,2) with +100 reward and done=True
    next_s, r, done, info = env.step(Action.RIGHT)
    assert next_s == (0, 2)
    assert r == 100.0
    assert done is True
    assert info["goal"] is True

    # Terminal state stays absorbing with 0 reward
    next_s, r, done, info = env.step(Action.LEFT)
    assert next_s == (0, 2)
    assert r == 0.0
    assert done is True


def test_transition_probability_normalization_and_stochastic_sum():
    env = GridWorldEnv(
        rows=4,
        columns=4,
        start_position=(0, 0),
        goal_position=(3, 3),
        obstacles=[(1, 1)],
        intended_prob=4.0,
        slip_left_prob=0.5,
        slip_right_prob=0.5,
    )
    assert math.isclose(env.intended_prob, 0.8, rel_tol=1e-6)
    assert math.isclose(env.slip_left_prob, 0.1, rel_tol=1e-6)
    assert math.isclose(env.slip_right_prob, 0.1, rel_tol=1e-6)

    mdp = MarkovDecisionProcess(env, gamma=0.95)
    assert (1, 1) not in mdp.states
    assert len(mdp.states) == 15

    for s in mdp.states:
        for a in mdp.actions:
            total_p = sum(prob for prob, *_ in mdp.transitions[s][a])
            assert math.isclose(total_p, 1.0, rel_tol=1e-6)


def test_maze_validator_and_generator():
    valid = MazeValidator.validate_maze(
        rows=4,
        columns=4,
        start_position=[0, 0],
        goal_position=[3, 3],
        obstacles=[[0, 1], [1, 1], [2, 1]],
    )
    assert valid["is_valid"] is True
    assert valid["is_reachable"] is True
    assert valid["shortest_path_length"] == 6

    blocked = MazeValidator.validate_maze(
        rows=4,
        columns=4,
        start_position=[0, 0],
        goal_position=[3, 3],
        obstacles=[[0, 1], [1, 0]],
    )
    assert blocked["is_valid"] is False
    assert blocked["is_reachable"] is False

    gen = MazeGenerator.generate("complex", rows=8, columns=8, seed=42, guarantee_reachable=True)
    check = MazeValidator.validate_maze(
        gen["rows"], gen["columns"], gen["start_position"], gen["goal_position"], gen["obstacles"]
    )
    assert check["is_valid"] is True


def test_stochastic_sampling_matches_transition_model():
    """Verify empirical stochastic transitions statistically match (0.8, 0.1, 0.1)."""
    env = GridWorldEnv(
        rows=3,
        columns=3,
        start_position=(1, 1),
        goal_position=(2, 2),
        obstacles=[],
        intended_prob=0.8,
        slip_left_prob=0.1,
        slip_right_prob=0.1,
        seed=12345,
    )
    counts = {(1, 2): 0, (0, 1): 0, (2, 1): 0}
    n_samples = 5000
    for _ in range(n_samples):
        env.current_state = (1, 1)
        next_state, _, _, _ = env.step(Action.RIGHT)
        assert next_state in counts
        counts[next_state] += 1

    assert abs(counts[(1, 2)] / n_samples - 0.8) < 0.025  # Intended RIGHT
    assert abs(counts[(0, 1)] / n_samples - 0.1) < 0.025  # Slip LEFT -> UP
    assert abs(counts[(2, 1)] / n_samples - 0.1) < 0.025  # Slip RIGHT -> DOWN
