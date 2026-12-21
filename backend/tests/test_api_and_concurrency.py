from concurrent.futures import ThreadPoolExecutor
from fastapi.testclient import TestClient

from app.main import app
from app.persistence.models import ExperimentModel, AlgorithmRunModel
from app.services.experiment_service import ExperimentService
from app.schemas.experiment import ExperimentCreate, AlgorithmConfigRequest


def test_health_algorithms_and_maze_crud(isolated_db):
    client = TestClient(app)

    h = client.get("/api/v1/health")
    assert h.status_code == 200
    assert h.json()["database"] == "connected"

    algos = client.get("/api/v1/algorithms")
    assert algos.status_code == 200
    assert algos.json()["count"] == 6

    # Invalid unreachable maze returns 422
    bad_maze = client.post("/api/v1/mazes", json={
        "name": "Blocked",
        "rows": 4,
        "columns": 4,
        "start_position": [0, 0],
        "goal_position": [3, 3],
        "obstacles": [[0, 1], [1, 0]],
    })
    assert bad_maze.status_code == 422

    # Valid CRUD
    created = client.post("/api/v1/mazes", json={
        "name": "Test Grid",
        "rows": 4,
        "columns": 4,
        "start_position": [0, 0],
        "goal_position": [3, 3],
        "obstacles": [[1, 1]],
    })
    assert created.status_code == 201
    maze_id = created.json()["id"]

    fetched = client.get(f"/api/v1/mazes/{maze_id}")
    assert fetched.status_code == 200
    assert fetched.json()["name"] == "Test Grid"

    updated = client.put(f"/api/v1/mazes/{maze_id}", json={"name": "Test Grid Updated"})
    assert updated.status_code == 200
    assert updated.json()["name"] == "Test Grid Updated"

    deleted = client.delete(f"/api/v1/mazes/{maze_id}")
    assert deleted.status_code == 204
    assert client.get(f"/api/v1/mazes/{maze_id}").status_code == 404


def test_concurrency_atomic_experiment_claim(isolated_db):
    SessionLocal, _ = isolated_db
    db = SessionLocal()
    exp = ExperimentService.create_experiment(
        db,
        ExperimentCreate(
            name="Concurrency Claim Test",
            maze_definition={
                "name": "Tiny",
                "rows": 3,
                "columns": 3,
                "start_position": [0, 0],
                "goal_position": [2, 2],
                "obstacles": [],
            },
            algorithms=[AlgorithmConfigRequest(algorithm_id="value_iteration", parameters={"gamma": 0.95})],
            random_seeds=[42],
            evaluation_episodes=5,
        ),
    )
    exp_id = exp.id
    db.close()

    def try_claim(_):
        s = SessionLocal()
        try:
            return ExperimentService.claim_experiment(s, exp_id)
        finally:
            s.close()

    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(try_claim, range(8)))

    assert results.count(True) == 1
    assert results.count(False) == 7

    # Completed or cancelled experiment cannot be claimed again
    db2 = SessionLocal()
    ExperimentService.execute_experiment(db2, exp_id, already_claimed=True)
    assert ExperimentService.claim_experiment(db2, exp_id) is False
    db2.close()


def test_multiseed_artifacts_collision_insights_and_exports(isolated_db):
    SessionLocal, _ = isolated_db
    db = SessionLocal()
    exp = ExperimentService.create_experiment(
        db,
        ExperimentCreate(
            name="MultiSeed Test",
            maze_definition={
                "name": "4x4 Stochastic",
                "rows": 4,
                "columns": 4,
                "start_position": [0, 0],
                "goal_position": [3, 3],
                "obstacles": [[1, 1]],
                "movement_dynamics": {"intended_prob": 0.8, "slip_left_prob": 0.1, "slip_right_prob": 0.1},
                "rewards": {"step_reward": -1.0, "goal_reward": 100.0, "collision_penalty": -10.0},
            },
            algorithms=[
                AlgorithmConfigRequest(algorithm_id="value_iteration", parameters={"gamma": 0.95, "theta": 1e-4}),
                AlgorithmConfigRequest(algorithm_id="q_learning", parameters={"alpha": 0.15, "gamma": 0.95, "epsilon": 0.3, "episodes": 40}),
            ],
            random_seeds=[42, 123],
            evaluation_episodes=10,
        ),
    )
    ExperimentService.execute_experiment(db, exp.id)
    db.close()

    client = TestClient(app)
    exp_res = client.get(f"/api/v1/experiments/{exp.id}")
    assert exp_res.status_code == 200
    data = exp_res.json()
    assert data["status"] == "completed"
    assert len(data["runs"]) == 2

    ql_run = data["runs"][1]
    assert set(ql_run["seed_artifacts"].keys()) == {"42", "123"}
    rep_seed = ql_run["evaluation_result"]["result_statistics"]["representative_seed"]
    assert rep_seed in (42, 123)
    # Representative top-level artifacts must match that exact representative seed
    assert ql_run["q_table"] == ql_run["seed_artifacts"][str(rep_seed)]["q_table"]
    assert ql_run["policy"] == ql_run["seed_artifacts"][str(rep_seed)]["policy"]
    assert ql_run["evaluation_result"]["sample_trajectory"] == ql_run["seed_artifacts"][str(rep_seed)]["sample_trajectory"]

    comp_res = client.get(f"/api/v1/experiments/{exp.id}/results")
    assert comp_res.status_code == 200
    comp = comp_res.json()
    # Collision rate insight must NOT be multiplied by 100 twice
    safety_insight = [i for i in comp["insights"] if "collision rate" in i.lower()][0]
    pct_str = safety_insight.split("(")[1].split("%")[0]
    assert 0.0 <= float(pct_str) <= 100.0
    # Training curve averaged across 2 seeds
    assert comp["training_curves"]["Q-Learning"][0]["num_seeds"] == 2
    assert "Value Iteration" in comp["convergence_data"]

    csv_res = client.get(f"/api/v1/experiments/{exp.id}/export?format=csv")
    assert csv_res.status_code == 200
    assert "Collision Rate (%)" in csv_res.text

    stats_res = client.get("/api/v1/experiments/stats")
    assert stats_res.status_code == 200
    assert stats_res.json()["completed"] == 1

    list_res = client.get("/api/v1/experiments?skip=0&limit=1")
    assert list_res.status_code == 200
    assert list_res.headers["x-total-count"] == "1"


def test_cancel_queued_experiment_blocks_execution(isolated_db):
    SessionLocal, _ = isolated_db
    client = TestClient(app)

    db = SessionLocal()
    exp = ExperimentService.create_experiment(
        db,
        ExperimentCreate(
            name="Cancel Test",
            maze_definition={
                "name": "Tiny",
                "rows": 3,
                "columns": 3,
                "start_position": [0, 0],
                "goal_position": [2, 2],
                "obstacles": [],
            },
            algorithms=[AlgorithmConfigRequest(algorithm_id="value_iteration", parameters={})],
        ),
    )
    exp_id = exp.id
    db.close()

    cancel = client.post(f"/api/v1/experiments/{exp_id}/cancel")
    assert cancel.status_code == 200

    db2 = SessionLocal()
    assert ExperimentService.claim_experiment(db2, exp_id) is False
    db2.close()


def test_http_experiment_post_traces_and_error_responses(isolated_db):
    client = TestClient(app)

    # POST /experiments runs BackgroundTasks in TestClient using isolated_db
    resp = client.post("/api/v1/experiments", json={
        "name": "HTTP Lifecycle Test",
        "maze_definition": {
            "name": "3x3 Mini",
            "rows": 3,
            "columns": 3,
            "start_position": [0, 0],
            "goal_position": [2, 2],
            "obstacles": [[1, 1]],
        },
        "algorithms": [
            {"algorithm_id": "value_iteration", "parameters": {"gamma": 0.95}},
            {"algorithm_id": "q_learning", "parameters": {"episodes": 30}},
        ],
        "random_seeds": [42],
        "evaluation_episodes": 5,
    })
    assert resp.status_code == 201
    exp_id = resp.json()["id"]

    traces = client.get(f"/api/v1/experiments/{exp_id}/traces")
    assert traces.status_code == 200
    assert len(traces.json()) == 2

    assert client.get("/api/v1/experiments/999999").status_code == 404
    assert client.get("/api/v1/experiments/999999/results").status_code == 404
    assert client.post("/api/v1/experiments/999999/cancel").status_code == 404

    # Cannot cancel an already completed experiment
    assert client.post(f"/api/v1/experiments/{exp_id}/cancel").status_code == 400


def test_worker_claim_next_queued_experiment(isolated_db):
    SessionLocal, _ = isolated_db
    db = SessionLocal()
    e1 = ExperimentService.create_experiment(
        db,
        ExperimentCreate(
            name="Queued 1",
            maze_definition={
                "name": "Tiny",
                "rows": 3,
                "columns": 3,
                "start_position": [0, 0],
                "goal_position": [2, 2],
                "obstacles": [],
            },
            algorithms=[AlgorithmConfigRequest(algorithm_id="value_iteration", parameters={})],
        ),
    )
    e1_id = e1.id
    claimed = ExperimentService.claim_next_queued_experiment(db)
    assert claimed == e1_id
    assert ExperimentService.claim_next_queued_experiment(db) is None
    db.close()
