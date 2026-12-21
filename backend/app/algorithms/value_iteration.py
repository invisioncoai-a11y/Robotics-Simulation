import time
from typing import Dict, Tuple, List, Any, Optional, Callable
from app.core.environment import GridWorldEnv, Action
from app.core.mdp import MarkovDecisionProcess
from app.algorithms.base import BaseAlgorithm


class ValueIteration(BaseAlgorithm):
    """Dynamic Programming: Value Iteration.
    
    Solves for the optimal value function V*(s) via the Bellman Optimality Operator:
        V_{k+1}(s) = max_a sum_{s'} P(s' | s, a) [ R(s, a, s') + gamma * V_k(s') ]
    Terminates when max_s |V_{k+1}(s) - V_k(s)| < theta or max_iterations reached.
    """

    def __init__(
        self,
        env: GridWorldEnv,
        gamma: float = 0.95,
        theta: float = 1e-4,
        max_iterations: int = 1000,
    ):
        super().__init__(env)
        self.gamma = gamma
        self.theta = theta
        self.max_iterations = max_iterations
        self.mdp = MarkovDecisionProcess(env, gamma=gamma)

    def _extract_greedy_policy(self, V: Dict[Tuple[int, int], float]) -> Dict[Tuple[int, int], int]:
        """Extracts greedy deterministic policy from a state-value table V."""
        policy: Dict[Tuple[int, int], int] = {}
        for s in self.mdp.states:
            if self.mdp.is_terminal(s):
                policy[s] = int(Action.UP)
                continue

            best_action = Action.UP
            best_q = -float("inf")

            for a in self.mdp.actions:
                q_sa = 0.0
                for prob, next_s, reward, is_term, _ in self.mdp.transitions[s][a]:
                    v_next = 0.0 if is_term else V[next_s]
                    q_sa += prob * (reward + self.gamma * v_next)

                if q_sa > best_q:
                    best_q = q_sa
                    best_action = a

            policy[s] = int(best_action)
        return policy

    def train_or_plan(self, progress_callback: Optional[Callable[[float], None]] = None) -> Dict[str, Any]:
        start_time = time.perf_counter()

        # Initialize V(s) = 0 for all states
        V: Dict[Tuple[int, int], float] = {s: 0.0 for s in self.mdp.states}
        convergence_history: List[Dict[str, Any]] = []
        snapshots: List[Dict[str, Any]] = []

        # Record initial snapshot (iteration 0)
        snapshots.append({
            "iteration": 0,
            "delta": None,
            "values": {f"{r},{c}": 0.0 for (r, c) in V.keys()},
            "policy": {f"{r},{c}": act for (r, c), act in self._extract_greedy_policy(V).items()},
        })

        iteration = 0
        delta = 0.0
        recorded_iterations = {0}

        for it in range(1, self.max_iterations + 1):
            iteration = it
            delta = 0.0
            V_new: Dict[Tuple[int, int], float] = {}

            for s in self.mdp.states:
                if self.mdp.is_terminal(s):
                    V_new[s] = 0.0
                    continue

                action_values = []
                for a in self.mdp.actions:
                    q_sa = 0.0
                    for prob, next_s, reward, is_term, _ in self.mdp.transitions[s][a]:
                        v_next = 0.0 if is_term else V[next_s]
                        q_sa += prob * (reward + self.gamma * v_next)
                    action_values.append(q_sa)

                max_q = max(action_values) if action_values else 0.0
                V_new[s] = max_q
                delta = max(delta, abs(V[s] - max_q))

            V = V_new
            convergence_history.append({"iteration": it, "delta": round(float(delta), 6)})

            # Keep snapshots for early sweeps (<=10) and milestone iterations
            if it <= 10 or it in [15, 20, 25, 50, 100, 200, 500]:
                recorded_iterations.add(it)
                snap_policy = self._extract_greedy_policy(V)
                snapshots.append({
                    "iteration": it,
                    "delta": round(float(delta), 6),
                    "values": {f"{r},{c}": round(v, 4) for (r, c), v in V.items()},
                    "policy": {f"{r},{c}": act for (r, c), act in snap_policy.items()},
                })

            if progress_callback and it % 5 == 0:
                progress_callback(min(100.0, (it / self.max_iterations) * 100.0))

            if delta < self.theta:
                break

        # Extract final optimal policy pi*(s) = argmax_a sum_{s'} P(s'|s,a)[R + gamma * V(s')]
        policy = self._extract_greedy_policy(V)

        self.execution_duration = round(time.perf_counter() - start_time, 4)
        self.value_table = V
        self.policy = policy

        # Record final snapshot if not already recorded at this exact iteration
        if iteration not in recorded_iterations:
            snapshots.append({
                "iteration": iteration,
                "delta": round(float(delta), 6),
                "values": {f"{r},{c}": round(v, 4) for (r, c), v in V.items()},
                "policy": {f"{r},{c}": act for (r, c), act in policy.items()},
                "is_final": True,
            })
        elif snapshots:
            snapshots[-1]["is_final"] = True

        self.diagnostic_summary = {
            "algorithm": "Value Iteration",
            "converged": delta < self.theta,
            "final_delta": round(float(delta), 6),
            "iterations": iteration,
            "gamma": self.gamma,
            "theta": self.theta,
            "duration_seconds": self.execution_duration,
            "convergence_history": convergence_history,
            "snapshots": snapshots,
        }

        if progress_callback:
            progress_callback(100.0)

        return self.diagnostic_summary

