import time
from typing import Dict, Tuple, List, Any, Optional, Callable
import numpy as np
from app.core.environment import GridWorldEnv, Action
from app.algorithms.base import BaseAlgorithm


class MonteCarloControl(BaseAlgorithm):
    """Model-Free Reinforcement Learning: First-Visit Monte Carlo Control.
    
    Learns state-action values Q(s, a) directly from sampled complete episode returns
    G_t without bootstrapping:
        Q(S_t, A_t) <- Q(S_t, A_t) + alpha * [ G_t - Q(S_t, A_t) ]
    Contrasts zero-bias, high-variance Monte Carlo methods with TD bootstrapping.
    """

    def __init__(
        self,
        env: GridWorldEnv,
        alpha: float = 0.05,
        gamma: float = 0.95,
        epsilon: float = 0.3,
        episodes: int = 400,
        max_steps_per_episode: int = 200,
        epsilon_decay: float = 0.995,
        min_epsilon: float = 0.05,
        is_decaying: bool = True,
        seed: Optional[int] = 42,
    ):
        super().__init__(env)
        self.alpha = alpha
        self.gamma = gamma
        self.initial_epsilon = epsilon
        self.epsilon = epsilon
        self.episodes = episodes
        self.max_steps_per_episode = max_steps_per_episode
        self.epsilon_decay = epsilon_decay
        self.min_epsilon = min_epsilon
        self.is_decaying = is_decaying
        self.seed = seed
        self.rng = np.random.default_rng(seed)

    def _select_action(
        self, state: Tuple[int, int], Q: Dict[Tuple[int, int], Dict[int, float]], eps: float
    ) -> int:
        if self.rng.random() < eps:
            return int(self.rng.choice([0, 1, 2, 3]))

        q_values = Q[state]
        max_val = max(q_values.values())
        best_actions = [a for a, val in q_values.items() if abs(val - max_val) < 1e-9]
        return int(self.rng.choice(best_actions))

    def train_or_plan(self, progress_callback: Optional[Callable[[float], None]] = None) -> Dict[str, Any]:
        start_time = time.perf_counter()

        Q: Dict[Tuple[int, int], Dict[int, float]] = {}
        for r in range(self.env.rows):
            for c in range(self.env.columns):
                if (r, c) not in self.env.obstacles:
                    Q[(r, c)] = {int(a): 0.0 for a in [Action.UP, Action.RIGHT, Action.DOWN, Action.LEFT]}

        train_env = GridWorldEnv(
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
            seed=self.seed,
        )

        eps = self.initial_epsilon
        history: List[Dict[str, Any]] = []

        for ep in range(1, self.episodes + 1):
            state = train_env.reset()
            ep_states: List[Tuple[int, int]] = []
            ep_actions: List[int] = []
            ep_rewards: List[float] = []
            ep_collisions = 0

            # 1. Generate full episode
            for step in range(self.max_steps_per_episode):
                action = self._select_action(state, Q, eps)
                next_state, reward, done, info = train_env.step(action)

                ep_states.append(state)
                ep_actions.append(action)
                ep_rewards.append(reward)
                if info.get("collision"):
                    ep_collisions += 1

                state = next_state
                if done:
                    break

            # 2. Compute returns G_t backwards and update Q
            G = 0.0
            visited_sa = set()
            T = len(ep_states)

            for t in reversed(range(T)):
                G = ep_rewards[t] + self.gamma * G
                sa = (ep_states[t], ep_actions[t])

                # First-visit check
                if sa not in visited_sa:
                    visited_sa.add(sa)
                    st, at = sa
                    Q[st][at] += self.alpha * (G - Q[st][at])

            is_success = ep_states[-1] == train_env.goal_position or (T > 0 and train_env.is_terminal(state))
            history.append({
                "episode": ep,
                "cumulative_reward": round(float(sum(ep_rewards)), 2),
                "steps": T,
                "collisions": ep_collisions,
                "success": bool(is_success),
                "epsilon": round(float(eps), 4),
            })

            if self.is_decaying:
                eps = max(self.min_epsilon, eps * self.epsilon_decay)

            if progress_callback and ep % max(1, self.episodes // 20) == 0:
                progress_callback(min(100.0, (ep / self.episodes) * 100.0))

        # Extract greedy policy and V(s) = max_a Q(s, a)
        policy: Dict[Tuple[int, int], int] = {}
        V: Dict[Tuple[int, int], float] = {}

        for state, action_dict in Q.items():
            max_q = max(action_dict.values())
            best_actions = [a for a, val in action_dict.items() if abs(val - max_q) < 1e-9]
            policy[state] = int(best_actions[0])
            V[state] = round(float(max_q), 4)

        self.execution_duration = round(time.perf_counter() - start_time, 4)
        self.q_table = Q
        self.value_table = V
        self.policy = policy
        self.training_history = history

        self.diagnostic_summary = {
            "algorithm": "Monte Carlo Control",
            "episodes": self.episodes,
            "alpha": self.alpha,
            "gamma": self.gamma,
            "initial_epsilon": self.initial_epsilon,
            "final_epsilon": round(float(eps), 4),
            "duration_seconds": self.execution_duration,
            "final_episode_reward": history[-1]["cumulative_reward"] if history else 0.0,
            "average_last_50_reward": round(
                float(np.mean([h["cumulative_reward"] for h in history[-50:]])), 2
            ) if len(history) >= 50 else (history[-1]["cumulative_reward"] if history else 0.0),
        }

        if progress_callback:
            progress_callback(100.0)

        return self.diagnostic_summary
