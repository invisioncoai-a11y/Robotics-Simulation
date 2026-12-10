from enum import IntEnum
from typing import Tuple, List, Dict, Any, Optional
import numpy as np


class Action(IntEnum):
    UP = 0
    RIGHT = 1
    DOWN = 2
    LEFT = 3


ACTION_DELTAS: Dict[Action, Tuple[int, int]] = {
    Action.UP: (-1, 0),
    Action.RIGHT: (0, 1),
    Action.DOWN: (1, 0),
    Action.LEFT: (0, -1),
}

ACTION_NAMES: Dict[Action, str] = {
    Action.UP: "UP",
    Action.RIGHT: "RIGHT",
    Action.DOWN: "DOWN",
    Action.LEFT: "LEFT",
}

# Left and Right relative to the heading
SLIP_LEFT: Dict[Action, Action] = {
    Action.UP: Action.LEFT,
    Action.RIGHT: Action.UP,
    Action.DOWN: Action.RIGHT,
    Action.LEFT: Action.DOWN,
}

SLIP_RIGHT: Dict[Action, Action] = {
    Action.UP: Action.RIGHT,
    Action.RIGHT: Action.DOWN,
    Action.DOWN: Action.LEFT,
    Action.LEFT: Action.UP,
}


class GridWorldEnv:
    """Simulated Grid World Environment for Autonomous Robot Navigation.
    
    Adheres strictly to MDP standards:
    - State space S: (row, col) coordinates within [0..rows-1, 0..cols-1]
    - Action space A: {UP=0, RIGHT=1, DOWN=2, LEFT=3}
    - Transitions P(s' | s, a) with configurable stochastic slip probabilities
    - Reward function R(s, a, s')
    """

    def __init__(
        self,
        rows: int = 8,
        columns: int = 8,
        start_position: Tuple[int, int] = (0, 0),
        goal_position: Tuple[int, int] = (7, 7),
        obstacles: Optional[List[Tuple[int, int]]] = None,
        intended_prob: float = 0.8,
        slip_left_prob: float = 0.1,
        slip_right_prob: float = 0.1,
        step_reward: float = -1.0,
        goal_reward: float = 100.0,
        collision_penalty: float = -10.0,
        seed: Optional[int] = None,
    ):
        self.rows = rows
        self.columns = columns
        self.start_position = tuple(start_position)
        self.goal_position = tuple(goal_position)
        self.obstacles = set(tuple(o) for o in (obstacles or []))

        # Transition probabilities normalization
        total_p = intended_prob + slip_left_prob + slip_right_prob
        if abs(total_p - 1.0) > 1e-6 and total_p > 0:
            self.intended_prob = intended_prob / total_p
            self.slip_left_prob = slip_left_prob / total_p
            self.slip_right_prob = slip_right_prob / total_p
        else:
            self.intended_prob = intended_prob
            self.slip_left_prob = slip_left_prob
            self.slip_right_prob = slip_right_prob

        self.step_reward = step_reward
        self.goal_reward = goal_reward
        self.collision_penalty = collision_penalty

        self.rng = np.random.default_rng(seed)
        self.current_state = self.start_position

    def seed(self, seed: Optional[int] = None) -> None:
        self.rng = np.random.default_rng(seed)

    def is_valid_cell(self, r: int, c: int) -> bool:
        return 0 <= r < self.rows and 0 <= c < self.columns and (r, c) not in self.obstacles

    def is_terminal(self, state: Tuple[int, int]) -> bool:
        return state == self.goal_position

    def reset(self) -> Tuple[int, int]:
        self.current_state = self.start_position
        return self.current_state

    def get_transition_distribution(
        self, state: Tuple[int, int], action: Action
    ) -> List[Tuple[float, Tuple[int, int], float, bool, bool]]:
        """Returns list of (probability, next_state, reward, is_terminal, is_collision).
        Transition probabilities strictly sum to 1.0.
        """
        if self.is_terminal(state):
            # Terminal absorbing state
            return [(1.0, state, 0.0, True, False)]

        outcomes = []
        action_prob_pairs = [
            (self.intended_prob, action),
            (self.slip_left_prob, SLIP_LEFT[action]),
            (self.slip_right_prob, SLIP_RIGHT[action]),
        ]

        for prob, executed_action in action_prob_pairs:
            if prob <= 0:
                continue

            dr, dc = ACTION_DELTAS[executed_action]
            nr, nc = state[0] + dr, state[1] + dc

            if not self.is_valid_cell(nr, nc):
                # Collision: stay in current state, incur collision penalty
                next_s = state
                reward = self.collision_penalty
                is_collision = True
                is_term = False
            else:
                next_s = (nr, nc)
                is_collision = False
                if next_s == self.goal_position:
                    reward = self.goal_reward
                    is_term = True
                else:
                    reward = self.step_reward
                    is_term = False

            outcomes.append((prob, next_s, reward, is_term, is_collision))

        return outcomes

    def step(self, action: int) -> Tuple[Tuple[int, int], float, bool, Dict[str, Any]]:
        """Executes a single step in the environment.
        Returns: (next_state, reward, done, info)
        """
        if self.is_terminal(self.current_state):
            return self.current_state, 0.0, True, {"collision": False, "goal": True}

        act = Action(action)
        transitions = self.get_transition_distribution(self.current_state, act)

        probs = [t[0] for t in transitions]
        idx = self.rng.choice(len(transitions), p=probs)
        _, next_state, reward, done, collision = transitions[idx]

        self.current_state = next_state
        info = {
            "collision": collision,
            "goal": done and next_state == self.goal_position,
        }
        return next_state, reward, done, info

