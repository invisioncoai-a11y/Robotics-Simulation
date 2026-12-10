from abc import ABC, abstractmethod
from typing import Dict, Tuple, List, Any, Optional, Callable
import time
import numpy as np
from app.core.environment import GridWorldEnv, Action


class BaseAlgorithm(ABC):
    """Abstract base class for all planning and reinforcement learning algorithms."""

    def __init__(self, env: GridWorldEnv):
        self.env = env
        self.policy: Dict[Tuple[int, int], int] = {}
        self.value_table: Optional[Dict[Tuple[int, int], float]] = None
        self.q_table: Optional[Dict[Tuple[int, int], Dict[int, float]]] = None
        self.training_history: List[Dict[str, Any]] = []
        self.diagnostic_summary: Dict[str, Any] = {}
        self.execution_duration: float = 0.0

    @abstractmethod
    def train_or_plan(self, progress_callback: Optional[Callable[[float], None]] = None) -> Dict[str, Any]:
        """Runs the planning or learning algorithm."""
        pass

    def get_policy(self) -> Dict[Tuple[int, int], int]:
        return self.policy

    def evaluate(
        self,
        episodes: int = 100,
        max_steps: int = 200,
        seed: Optional[int] = 42,
    ) -> Dict[str, Any]:
        """Standardized, fair evaluation protocol.
        
        Evaluates the current greedy policy in the environment across fixed episodes.
        Separates training exploration from deterministic evaluation.
        """
        eval_env = GridWorldEnv(
            rows=self.env.rows,
            columns=self.env.columns,
            start_position=self.env.start_position,
            goal_position=self.env.goal_position,
            obstacles=list(self.env.obstacles),
            intended_prob=self.env.intended_prob,
            slip_left_prob=self.env.slip_left_prob,
            slip_right_prob=self.env.slip_right_prob,
            step_reward=self.env.step_reward,
            goal_reward=self.env.goal_reward,
            collision_penalty=self.env.collision_penalty,
            seed=seed,
        )

        success_count = 0
        path_lengths = []
        cumulative_rewards = []
        total_collisions = 0
        total_executed_steps = 0
        sample_trajectory: List[Dict[str, Any]] = []

        start_eval_time = time.perf_counter()

        for ep in range(episodes):
            state = eval_env.reset()
            ep_reward = 0.0
            ep_collisions = 0
            ep_steps = 0
            ep_trajectory = []

            for step in range(max_steps):
                action = self.policy.get(state, Action.UP)
                next_state, reward, done, info = eval_env.step(action)

                ep_reward += reward
                ep_steps += 1
                if info.get("collision"):
                    ep_collisions += 1

                step_record = {
                    "step": step,
                    "state": [state[0], state[1]],
                    "action": int(action),
                    "next_state": [next_state[0], next_state[1]],
                    "reward": reward,
                    "collision": bool(info.get("collision")),
                    "done": bool(done),
                }
                ep_trajectory.append(step_record)

                state = next_state
                if done:
                    break

            is_success = state == eval_env.goal_position
            if is_success:
                success_count += 1
                path_lengths.append(ep_steps)

            cumulative_rewards.append(ep_reward)
            total_collisions += ep_collisions
            total_executed_steps += ep_steps

            if ep == 0:
                sample_trajectory = ep_trajectory

        eval_duration = time.perf_counter() - start_eval_time
        success_rate = (success_count / episodes) * 100.0 if episodes > 0 else 0.0
        avg_path_length = float(np.mean(path_lengths)) if path_lengths else float(max_steps)
        avg_reward = float(np.mean(cumulative_rewards)) if cumulative_rewards else 0.0
        # Scientifically rigorous metric: percentage of actual executed action steps resulting in collision
        collision_rate = (total_collisions / total_executed_steps * 100.0) if total_executed_steps > 0 else 0.0
        collisions_per_episode = total_collisions / episodes if episodes > 0 else 0.0

        return {
            "success_rate": round(success_rate, 2),
            "average_path_length": round(avg_path_length, 2),
            "average_cumulative_reward": round(avg_reward, 2),
            "collision_rate": round(collision_rate, 2),
            "total_collisions": total_collisions,
            "total_executed_steps": total_executed_steps,
            "collisions_per_episode": round(collisions_per_episode, 2),
            "evaluation_episodes": episodes,
            "evaluation_duration": round(eval_duration, 4),
            "sample_trajectory": sample_trajectory,
            "result_statistics": {
                "std_reward": round(float(np.std(cumulative_rewards)), 2) if cumulative_rewards else 0.0,
                "min_reward": round(float(np.min(cumulative_rewards)), 2) if cumulative_rewards else 0.0,
                "max_reward": round(float(np.max(cumulative_rewards)), 2) if cumulative_rewards else 0.0,
                "total_executed_steps": total_executed_steps,
                "collisions_per_episode": round(collisions_per_episode, 2),
            },
        }

    def serialize_policy(self) -> Dict[str, int]:
        return {f"{r},{c}": int(act) for (r, c), act in self.policy.items()}

    def serialize_value_table(self) -> Optional[Dict[str, float]]:
        if self.value_table is None:
            return None
        return {f"{r},{c}": round(float(val), 4) for (r, c), val in self.value_table.items()}

    def serialize_q_table(self) -> Optional[Dict[str, Dict[str, float]]]:
        if self.q_table is None:
            return None
        out = {}
        for (r, c), actions_dict in self.q_table.items():
            key = f"{r},{c}"
            out[key] = {str(a): round(float(q), 4) for a, q in actions_dict.items()}
        return out

