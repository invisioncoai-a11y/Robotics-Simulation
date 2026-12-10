from typing import List, Tuple, Dict
from app.core.environment import GridWorldEnv, Action


class MarkovDecisionProcess:
    """Explicit formal MDP representation: <S, A, P, R, gamma, S_terminal>."""

    def __init__(self, env: GridWorldEnv, gamma: float = 0.95):
        self.env = env
        self.gamma = gamma

        # Build state space S: all valid cells
        self.states: List[Tuple[int, int]] = []
        for r in range(env.rows):
            for c in range(env.columns):
                if (r, c) not in env.obstacles:
                    self.states.append((r, c))

        self.actions: List[Action] = [Action.UP, Action.RIGHT, Action.DOWN, Action.LEFT]
        self.goal_state = env.goal_position

        # Precompute transition models: P[s][a] = [(prob, next_s, reward, is_term, is_collision)]
        self.transitions: Dict[Tuple[int, int], Dict[Action, List[Tuple[float, Tuple[int, int], float, bool, bool]]]] = {}
        for s in self.states:
            self.transitions[s] = {}
            for a in self.actions:
                self.transitions[s][a] = env.get_transition_distribution(s, a)

    def is_terminal(self, s: Tuple[int, int]) -> bool:
        return self.env.is_terminal(s)

