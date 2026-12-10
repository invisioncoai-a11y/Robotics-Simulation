from app.persistence.database import SessionLocal
from app.persistence.models import MazeModel
from app.core.maze_validator import MazeGenerator


def seed_default_mazes():
    db = SessionLocal()
    try:
        count = db.query(MazeModel).count()
        if count == 0:
            default_maze = MazeModel(
                name="AI630 Benchmark 8x8",
                description="Official AI630 Robotics default 8x8 grid with fixed obstacles and corner start/goal positions.",
                rows=8,
                columns=8,
                start_position=[0, 0],
                goal_position=[7, 7],
                obstacles=[
                    [1, 2], [2, 2], [3, 2],
                    [4, 5], [5, 5], [6, 5],
                    [2, 4], [3, 4],
                ],
                movement_dynamics={
                    "intended_prob": 0.8,
                    "slip_left_prob": 0.1,
                    "slip_right_prob": 0.1,
                },
                rewards={
                    "step_reward": -1.0,
                    "goal_reward": 100.0,
                    "collision_penalty": -10.0,
                },
            )
            db.add(default_maze)

            simple = MazeGenerator.generate("simple", 8, 8, seed=42)
            simple_maze = MazeModel(
                name="Simple Corridor 8x8",
                description="Simple maze with central barrier wall and clear turning points.",
                rows=simple["rows"],
                columns=simple["columns"],
                start_position=simple["start_position"],
                goal_position=simple["goal_position"],
                obstacles=simple["obstacles"],
                movement_dynamics={"intended_prob": 0.8, "slip_left_prob": 0.1, "slip_right_prob": 0.1},
                rewards={"step_reward": -1.0, "goal_reward": 100.0, "collision_penalty": -10.0},
            )
            db.add(simple_maze)

            complex_data = MazeGenerator.generate("complex", 8, 8, seed=42)
            complex_maze = MazeModel(
                name="Complex Serpentine 8x8",
                description="Challenging serpentine labyrinth requiring multiple directional switches.",
                rows=complex_data["rows"],
                columns=complex_data["columns"],
                start_position=complex_data["start_position"],
                goal_position=complex_data["goal_position"],
                obstacles=complex_data["obstacles"],
                movement_dynamics={"intended_prob": 0.8, "slip_left_prob": 0.1, "slip_right_prob": 0.1},
                rewards={"step_reward": -1.0, "goal_reward": 100.0, "collision_penalty": -10.0},
            )
            db.add(complex_maze)

            db.commit()
            print("Successfully seeded default mazes.")
    finally:
        db.close()


if __name__ == "__main__":
    seed_default_mazes()

