import time
from typing import Dict, Tuple, List, Any, Optional, Callable
from app.core.environment import GridWorldEnv, Action
from app.core.mdp import MarkovDecisionProcess
from app.algorithms.base import BaseAlgorithm


class PolicyIteration(BaseAlgorithm):
    """Dynamic Programming: Policy Iteration.
    
    Alternates between:
    1. Policy Evaluation: Calculates V^pi(s) for the current policy pi.
    2. Policy Improvement: Generates a strictly better (or equal) policy pi' = greedy(V^pi).
    Terminates when pi' == pi for all states (policy is stable) or max iterations reached.
    """

    def __init__(
        self,
        env: GridWorldEnv,
        gamma: float = 0.95,
        theta_eval: float = 1e-4,
        max_policy_iterations: int = 100,
        max_eval_iterations: int = 500,
    ):
        super().__init__(env)
        self.gamma = gamma
        self.theta_eval = theta_eval
        self.max_policy_iterations = max_policy_iterations
        self.max_eval_iterations = max_eval_iterations
        self.mdp = MarkovDecisionProcess(env, gamma=gamma)

    def train_or_plan(self, progress_callback: Optional[Callable[[float], None]] = None) -> Dict[str, Any]:
        start_time = time.perf_counter()

        # Initialize arbitrary policy: e.g. UP for all states
        policy: Dict[Tuple[int, int], int] = {
            s: int(Action.UP) for s in self.mdp.states
        }
        # Initialize value function
        V: Dict[Tuple[int, int], float] = {s: 0.0 for s in self.mdp.states}

        iteration_diagnostics: List[Dict[str, Any]] = []
        convergence_history: List[Dict[str, Any]] = []
        snapshots: List[Dict[str, Any]] = []

        policy_stable = False
        iteration = 0

        # Snapshot initial policy
        snapshots.append({
            "iteration": 0,
            "delta": None,
            "policy_changes": None,
            "policy": {f"{r},{c}": int(act) for (r, c), act in policy.items()},
            "values": {f"{r},{c}": 0.0 for (r, c) in V.items()},
        })

        for it in range(1, self.max_policy_iterations + 1):
            iteration = it

            # --- STEP 1: Policy Evaluation ---
            eval_sweeps = 0
            delta = 0.0
            for eval_it in range(1, self.max_eval_iterations + 1):
                eval_sweeps = eval_it
                delta = 0.0
                V_new: Dict[Tuple[int, int], float] = {}

                for s in self.mdp.states:
                    if self.mdp.is_terminal(s):
                        V_new[s] = 0.0
                        continue

                    a = Action(policy[s])
                    v_s = 0.0
                    for prob, next_s, reward, is_term, _ in self.mdp.transitions[s][a]:
                        v_next = 0.0 if is_term else V[next_s]
                        v_s += prob * (reward + self.gamma * v_next)

                    V_new[s] = v_s
                    delta = max(delta, abs(V[s] - v_s))

                V = V_new
                if delta < self.theta_eval:
                    break

            # --- STEP 2: Policy Improvement ---
            policy_stable = True
            policy_changes = 0

            for s in self.mdp.states:
                if self.mdp.is_terminal(s):
                    continue

                old_action = policy[s]
                best_action = Action(old_action)
                best_q = -float("inf")

                for a in self.mdp.actions:
                    q_sa = 0.0
                    for prob, next_s, reward, is_term, _ in self.mdp.transitions[s][a]:
                        v_next = 0.0 if is_term else V[next_s]
                        q_sa += prob * (reward + self.gamma * v_next)

                    # Use small epsilon tolerance to prefer consistency
                    if q_sa > best_q + 1e-9:
                        best_q = q_sa
                        best_action = a

                if int(best_action) != old_action:
                    policy_stable = False
                    policy_changes += 1

                policy[s] = int(best_action)

            iteration_diagnostics.append({
                "iteration": it,
                "eval_sweeps": eval_sweeps,
                "eval_delta": round(float(delta), 6),
                "policy_changes": policy_changes,
                "stable": policy_stable,
            })
            convergence_history.append({
                "iteration": it,
                "delta": round(float(delta), 6),
                "policy_changes": policy_changes,
            })

            snapshots.append({
                "iteration": it,
                "delta": round(float(delta), 6),
                "eval_sweeps": eval_sweeps,
                "policy_changes": policy_changes,
                "policy": {f"{r},{c}": int(act) for (r, c), act in policy.items()},
                "values": {f"{r},{c}": round(v, 4) for (r, c), v in V.items()},
                "is_final": policy_stable or it == self.max_policy_iterations,
            })

            if progress_callback:
                progress_callback(min(100.0, (it / self.max_policy_iterations) * 100.0))

            if policy_stable:
                break

        self.execution_duration = round(time.perf_counter() - start_time, 4)
        self.value_table = V
        self.policy = policy

        self.diagnostic_summary = {
            "algorithm": "Policy Iteration",
            "policy_stable": policy_stable,
            "converged": policy_stable,
            "policy_iterations": iteration,
            "iterations": iteration,
            "gamma": self.gamma,
            "theta_eval": self.theta_eval,
            "duration_seconds": self.execution_duration,
            "iteration_diagnostics": iteration_diagnostics,
            "convergence_history": convergence_history,
            "snapshots": snapshots,
        }

        if progress_callback:
            progress_callback(100.0)

        return self.diagnostic_summary

