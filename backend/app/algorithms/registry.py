from typing import Dict, Any, Type
from app.core.environment import GridWorldEnv
from app.algorithms.base import BaseAlgorithm
from app.algorithms.value_iteration import ValueIteration
from app.algorithms.policy_iteration import PolicyIteration
from app.algorithms.q_learning import QLearning
from app.algorithms.sarsa import SARSA
from app.algorithms.dyna_q import DynaQ
from app.algorithms.monte_carlo import MonteCarloControl


ALGORITHM_METADATA = [
    {
        "id": "value_iteration",
        "name": "Value Iteration",
        "category": "Planning (Dynamic Programming)",
        "type": "model_based",
        "description": "Calculates optimal state values V*(s) using the Bellman Optimality Equation until convergence, then extracts the optimal policy.",
        "default_parameters": {
            "gamma": 0.95,
            "theta": 0.0001,
            "max_iterations": 1000,
        },
    },
    {
        "id": "policy_iteration",
        "name": "Policy Iteration",
        "category": "Planning (Dynamic Programming)",
        "type": "model_based",
        "description": "Alternates between Policy Evaluation (computing V^pi) and Policy Improvement (greedy policy update) until the policy stabilizes.",
        "default_parameters": {
            "gamma": 0.95,
            "theta_eval": 0.0001,
            "max_policy_iterations": 100,
            "max_eval_iterations": 500,
        },
    },
    {
        "id": "q_learning",
        "name": "Q-Learning",
        "category": "Model-Free Reinforcement Learning",
        "type": "model_free_off_policy",
        "description": "Learns the action-value function Q*(s, a) off-policy via TD learning using maximum next action values, independent of exploration policy.",
        "default_parameters": {
            "alpha": 0.1,
            "gamma": 0.95,
            "epsilon": 0.3,
            "episodes": 500,
            "max_steps_per_episode": 200,
            "epsilon_decay": 0.995,
            "min_epsilon": 0.05,
            "is_decaying": True,
            "seed": 42,
        },
    },
    {
        "id": "sarsa",
        "name": "SARSA",
        "category": "Model-Free Reinforcement Learning",
        "type": "model_free_on_policy",
        "description": "On-policy TD control learning Q(s, a) using the actual action a' executed by the behavior policy, accounting for exploration risk.",
        "default_parameters": {
            "alpha": 0.1,
            "gamma": 0.95,
            "epsilon": 0.3,
            "episodes": 500,
            "max_steps_per_episode": 200,
            "epsilon_decay": 0.995,
            "min_epsilon": 0.05,
            "is_decaying": True,
            "seed": 42,
        },
    },
    {
        "id": "dyna_q",
        "name": "Dyna-Q",
        "category": "Integrated Planning & Learning",
        "type": "integrated_model_based_rl",
        "description": "Integrates direct RL with model learning and k simulated planning steps to dramatically accelerate sample efficiency.",
        "default_parameters": {
            "alpha": 0.1,
            "gamma": 0.95,
            "epsilon": 0.3,
            "planning_steps": 5,
            "episodes": 350,
            "max_steps_per_episode": 200,
            "epsilon_decay": 0.995,
            "min_epsilon": 0.05,
            "is_decaying": True,
            "seed": 42,
        },
    },
    {
        "id": "monte_carlo",
        "name": "Monte Carlo Control",
        "category": "Model-Free Reinforcement Learning",
        "type": "model_free_monte_carlo",
        "description": "Learns Q(s, a) directly from complete sampled trajectory returns without bootstrapping, highlighting the zero-bias vs high-variance trade-off.",
        "default_parameters": {
            "alpha": 0.05,
            "gamma": 0.95,
            "epsilon": 0.3,
            "episodes": 400,
            "max_steps_per_episode": 200,
            "epsilon_decay": 0.995,
            "min_epsilon": 0.05,
            "is_decaying": True,
            "seed": 42,
        },
    },
]


ALGORITHM_CLASSES: Dict[str, Type[BaseAlgorithm]] = {
    "value_iteration": ValueIteration,
    "policy_iteration": PolicyIteration,
    "q_learning": QLearning,
    "sarsa": SARSA,
    "dyna_q": DynaQ,
    "monte_carlo": MonteCarloControl,
}


def get_available_algorithms():
    return ALGORITHM_METADATA


def create_algorithm(
    algorithm_id: str,
    env: GridWorldEnv,
    config: Dict[str, Any]
) -> BaseAlgorithm:
    if algorithm_id not in ALGORITHM_CLASSES:
        raise ValueError(f"Unknown algorithm: '{algorithm_id}'. Available: {list(ALGORITHM_CLASSES.keys())}")

    cls = ALGORITHM_CLASSES[algorithm_id]

    if algorithm_id == "value_iteration":
        return cls(
            env=env,
            gamma=float(config.get("gamma", 0.95)),
            theta=float(config.get("theta", 1e-4)),
            max_iterations=int(config.get("max_iterations", 1000)),
        )
    elif algorithm_id == "policy_iteration":
        return cls(
            env=env,
            gamma=float(config.get("gamma", 0.95)),
            theta_eval=float(config.get("theta_eval", 1e-4)),
            max_policy_iterations=int(config.get("max_policy_iterations", 100)),
            max_eval_iterations=int(config.get("max_eval_iterations", 500)),
        )
    elif algorithm_id == "dyna_q":
        return cls(
            env=env,
            alpha=float(config.get("alpha", 0.1)),
            gamma=float(config.get("gamma", 0.95)),
            epsilon=float(config.get("epsilon", 0.3)),
            planning_steps=int(config.get("planning_steps", 5)),
            episodes=int(config.get("episodes", 350)),
            max_steps_per_episode=int(config.get("max_steps_per_episode", 200)),
            epsilon_decay=float(config.get("epsilon_decay", 0.995)),
            min_epsilon=float(config.get("min_epsilon", 0.05)),
            is_decaying=bool(config.get("is_decaying", True)),
            seed=int(config["seed"]) if "seed" in config and config["seed"] is not None else 42,
        )
    elif algorithm_id in ["q_learning", "sarsa", "monte_carlo"]:
        return cls(
            env=env,
            alpha=float(config.get("alpha", 0.1 if algorithm_id != "monte_carlo" else 0.05)),
            gamma=float(config.get("gamma", 0.95)),
            epsilon=float(config.get("epsilon", 0.3)),
            episodes=int(config.get("episodes", 400 if algorithm_id == "monte_carlo" else 500)),
            max_steps_per_episode=int(config.get("max_steps_per_episode", 200)),
            epsilon_decay=float(config.get("epsilon_decay", 0.995)),
            min_epsilon=float(config.get("min_epsilon", 0.05)),
            is_decaying=bool(config.get("is_decaying", True)),
            seed=int(config["seed"]) if "seed" in config and config["seed"] is not None else 42,
        )
    raise ValueError(f"Unsupported algorithm: {algorithm_id}")
