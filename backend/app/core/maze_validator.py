from collections import deque
from typing import List, Tuple, Dict, Any, Optional
import random


class MazeValidator:
    """Validates grid consistency, coordinates, obstacle positions, and reachability."""

    @staticmethod
    def validate_maze(
        rows: int,
        columns: int,
        start_position: List[int],
        goal_position: List[int],
        obstacles: List[List[int]],
    ) -> Dict[str, Any]:
        errors: List[str] = []

        if rows < 3 or rows > 50:
            errors.append(f"Rows must be between 3 and 50 (got {rows})")
        if columns < 3 or columns > 50:
            errors.append(f"Columns must be between 3 and 50 (got {columns})")

        def _valid_pair(coord: Any) -> bool:
            return (
                isinstance(coord, (list, tuple))
                and len(coord) == 2
                and not isinstance(coord[0], bool)
                and not isinstance(coord[1], bool)
                and isinstance(coord[0], int)
                and isinstance(coord[1], int)
            )

        if not _valid_pair(start_position):
            errors.append("Start position must be a 2-element [row, col] integer coordinate")
        if not _valid_pair(goal_position):
            errors.append("Goal position must be a 2-element [row, col] integer coordinate")

        if errors:
            return {
                "is_valid": False,
                "errors": errors,
                "is_reachable": False,
                "shortest_path_length": None,
                "reachable_cells_count": 0,
                "total_cells": max(0, rows * columns) if isinstance(rows, int) and isinstance(columns, int) else 0,
                "obstacle_count": 0,
            }

        start = (start_position[0], start_position[1])
        goal = (goal_position[0], goal_position[1])

        if not (0 <= start[0] < rows and 0 <= start[1] < columns):
            errors.append(f"Start position {start} is out of bounds")

        if not (0 <= goal[0] < rows and 0 <= goal[1] < columns):
            errors.append(f"Goal position {goal} is out of bounds")

        if start == goal:
            errors.append("Start position and Goal position cannot be identical")

        obstacle_set = set()
        if not isinstance(obstacles, list):
            errors.append("Obstacles must be a list of [row, col] coordinates")
        else:
            for idx, obs in enumerate(obstacles):
                if not _valid_pair(obs):
                    errors.append(f"Obstacle #{idx} must be a 2-element [row, col] integer coordinate")
                    continue
                r, c = obs[0], obs[1]
                if not (0 <= r < rows and 0 <= c < columns):
                    errors.append(f"Obstacle #{idx} at [{r}, {c}] is out of bounds")
                elif (r, c) == start:
                    errors.append(f"Obstacle #{idx} cannot overlap Start position")
                elif (r, c) == goal:
                    errors.append(f"Obstacle #{idx} cannot overlap Goal position")
                elif (r, c) in obstacle_set:
                    errors.append(f"Obstacle #{idx} at [{r}, {c}] duplicates an earlier obstacle")
                else:
                    obstacle_set.add((r, c))

        is_reachable, path_length, reachable_cells = MazeValidator.check_reachability(
            rows, columns, start, goal, obstacle_set
        )

        if not is_reachable:
            errors.append("Goal is unreachable from Start position (no path exists)")

        return {
            "is_valid": len(errors) == 0,
            "errors": errors,
            "is_reachable": is_reachable,
            "shortest_path_length": path_length,
            "reachable_cells_count": reachable_cells,
            "total_cells": rows * columns,
            "obstacle_count": len(obstacle_set),
        }

    @staticmethod
    def check_reachability(
        rows: int,
        columns: int,
        start: Tuple[int, int],
        goal: Tuple[int, int],
        obstacles: set,
    ) -> Tuple[bool, Optional[int], int]:
        """BFS reachability check. Returns (reachable, shortest_path_length, reachable_count)."""
        queue = deque([(start[0], start[1], 0)])
        visited = {start}
        shortest_path = None

        while queue:
            r, c, dist = queue.popleft()
            if (r, c) == goal:
                shortest_path = dist
                break

            for dr, dc in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
                nr, nc = r + dr, c + dc
                if 0 <= nr < rows and 0 <= nc < columns and (nr, nc) not in obstacles and (nr, nc) not in visited:
                    visited.add((nr, nc))
                    queue.append((nr, nc, dist + 1))

        # Also complete queue search if needed to count all reachable cells
        full_visited = set(visited)
        q2 = deque(list(visited))
        while q2:
            r, c = q2.popleft()
            for dr, dc in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
                nr, nc = r + dr, c + dc
                if 0 <= nr < rows and 0 <= nc < columns and (nr, nc) not in obstacles and (nr, nc) not in full_visited:
                    full_visited.add((nr, nc))
                    q2.append((nr, nc))

        return (shortest_path is not None), shortest_path, len(full_visited)


class MazeGenerator:
    """Generates standard academic presets: Empty, Simple, Complex, Corridor, Random."""

    @staticmethod
    def generate(
        preset: str,
        rows: int = 8,
        columns: int = 8,
        seed: Optional[int] = None,
        guarantee_reachable: bool = True,
    ) -> Dict[str, Any]:
        rng = random.Random(seed)
        start = [0, 0]
        goal = [rows - 1, columns - 1]
        obstacles: List[List[int]] = []

        if preset == "empty":
            obstacles = []
        elif preset == "simple":
            # Simple maze: a few obstacles creating a couple of turns
            mid_r = rows // 2
            mid_c = columns // 2
            for c in range(1, columns - 2):
                if c != mid_c:
                    obstacles.append([mid_r, c])
        elif preset == "complex":
            # Complex maze: serpentine corridors
            for r in range(1, rows - 1, 2):
                if (r // 2) % 2 == 0:
                    for c in range(0, columns - 2):
                        obstacles.append([r, c])
                else:
                    for c in range(2, columns):
                        obstacles.append([r, c])
        elif preset == "corridor":
            # Single narrow winding corridor
            for r in range(rows):
                for c in range(columns):
                    if (r % 2 == 1 and c < columns - 1) or (r % 2 == 0 and c > 0 and r > 0 and r < rows - 1):
                        if (r, c) != (start[0], start[1]) and (r, c) != (goal[0], goal[1]):
                            obstacles.append([r, c])
        elif preset == "obstacle_dense":
            # Dense random scatter ~30% walls
            for r in range(rows):
                for c in range(columns):
                    if [r, c] != start and [r, c] != goal:
                        if rng.random() < 0.32:
                            obstacles.append([r, c])
        else:  # "random"
            for r in range(rows):
                for c in range(columns):
                    if [r, c] != start and [r, c] != goal:
                        if rng.random() < 0.22:
                            obstacles.append([r, c])

        # Filter out start and goal from obstacles
        obs_set = set((o[0], o[1]) for o in obstacles if o != start and o != goal)

        if guarantee_reachable:
            # Ensure path exists, remove blocking obstacles if needed
            reachable, _, _ = MazeValidator.check_reachability(
                rows, columns, (start[0], start[1]), (goal[0], goal[1]), obs_set
            )
            attempts = 0
            while not reachable and obs_set and attempts < 100:
                # Remove random obstacles along candidate lines
                to_remove = rng.choice(list(obs_set))
                obs_set.remove(to_remove)
                reachable, _, _ = MazeValidator.check_reachability(
                    rows, columns, (start[0], start[1]), (goal[0], goal[1]), obs_set
                )
                attempts += 1

        final_obstacles = sorted([[r, c] for r, c in obs_set])
        preset_title = preset.replace("_", " ").title()
        return {
            "name": f"{preset_title} Maze ({rows}x{columns})",
            "rows": rows,
            "columns": columns,
            "start_position": start,
            "goal_position": goal,
            "obstacles": final_obstacles,
            "movement_dynamics": {
                "intended_prob": 0.8,
                "slip_left_prob": 0.1,
                "slip_right_prob": 0.1,
            },
            "rewards": {
                "step_reward": -1.0,
                "goal_reward": 100.0,
                "collision_penalty": -10.0,
            },
        }

