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


def test_invalid_maze_inputs_return_422_and_leave_no_partial_rows(isolated_db):
    SessionLocal, _ = isolated_db
    client = TestClient(app, raise_server_exceptions=False)

    valid_payload = {
        "name": "Valid 5x5",
        "rows": 5,
        "columns": 5,
        "start_position": [0, 0],
        "goal_position": [4, 4],
        "obstacles": [[1, 1]],
    }
    ok_resp = client.post("/api/v1/mazes", json=valid_payload)
    assert ok_resp.status_code == 201
    created_id = ok_resp.json()["id"]

    invalid_payloads = [
        # Same start and goal + malformed obstacle coordinate (reproduces Swagger 500 regression)
        {
            "name": "Bad Same Start Goal & Short Obstacle",
            "rows": 5,
            "columns": 5,
            "start_position": [0, 0],
            "goal_position": [0, 0],
            "obstacles": [[1]],
        },
        # Same start and goal with valid obstacle syntax
        {
            "name": "Same Start Goal",
            "rows": 5,
            "columns": 5,
            "start_position": [2, 2],
            "goal_position": [2, 2],
            "obstacles": [],
        },
        # Malformed obstacle pair (too long)
        {
            "name": "Long Obstacle Coord",
            "rows": 5,
            "columns": 5,
            "start_position": [0, 0],
            "goal_position": [4, 4],
            "obstacles": [[1, 2, 3]],
        },
        # Duplicate obstacle coordinate
        {
            "name": "Duplicate Obstacle",
            "rows": 5,
            "columns": 5,
            "start_position": [0, 0],
            "goal_position": [4, 4],
            "obstacles": [[1, 1], [1, 1]],
        },
        # Invalid movement dynamics probability sum
        {
            "name": "Bad Probabilities",
            "rows": 5,
            "columns": 5,
            "start_position": [0, 0],
            "goal_position": [4, 4],
            "obstacles": [],
            "movement_dynamics": {"intended_prob": 0.9, "slip_left_prob": 0.5, "slip_right_prob": 0.5},
        },
        # Blank name
        {
            "name": "   ",
            "rows": 5,
            "columns": 5,
            "start_position": [0, 0],
            "goal_position": [4, 4],
            "obstacles": [],
        },
        # Out-of-bounds obstacle
        {
            "name": "OOB Obstacle",
            "rows": 5,
            "columns": 5,
            "start_position": [0, 0],
            "goal_position": [4, 4],
            "obstacles": [[9, 9]],
        },
    ]

    for payload in invalid_payloads:
        bad_resp = client.post("/api/v1/mazes", json=payload)
        assert bad_resp.status_code == 422
        assert "Traceback" not in bad_resp.text

    # Malformed JSON body -> 422 without 500
    malformed = client.post(
        "/api/v1/mazes",
        content="{not valid json",
        headers={"Content-Type": "application/json"},
    )
    assert malformed.status_code == 422

    # Partial invalid PUT update must return 422 without mutating saved maze
    bad_put = client.put(f"/api/v1/mazes/{created_id}", json={"obstacles": [[2]]})
    assert bad_put.status_code == 422

    # Only the 1 valid maze should exist in DB
    db = SessionLocal()
    from app.persistence.models import MazeModel
    assert db.query(MazeModel).count() == 1
    db.close()


def test_worker_ownership_and_stale_recovery(isolated_db, monkeypatch):
    from datetime import datetime, timedelta
    from app.configuration import settings
    from app.persistence.models import ExperimentModel

    SessionLocal, _ = isolated_db
    monkeypatch.setattr(settings, "use_external_worker", True)
    client = TestClient(app)

    # With use_external_worker=True, POST /experiments leaves it queued (not auto-run in BackgroundTasks)
    resp = client.post("/api/v1/experiments", json={
        "name": "External Worker Owned",
        "maze_definition": {
            "name": "Mini 3x3",
            "rows": 3,
            "columns": 3,
            "start_position": [0, 0],
            "goal_position": [2, 2],
            "obstacles": [],
        },
        "algorithms": [{"algorithm_id": "value_iteration", "parameters": {}}],
        "random_seeds": [42],
        "evaluation_episodes": 5,
    })
    assert resp.status_code == 201
    exp_id = resp.json()["id"]

    db = SessionLocal()
    exp = db.query(ExperimentModel).filter(ExperimentModel.id == exp_id).first()
    assert exp.status == "queued"

    # Simulate stale running experiment left behind after crash
    exp.status = "running"
    exp.started_at = datetime.utcnow() - timedelta(minutes=10)
    exp.runs[0].status = "running"
    exp.runs[0].progress = 25.0
    db.commit()

    recovered = ExperimentService.recover_stale_running_experiments(db, stale_after_seconds=60)
    assert recovered == 1
    db.refresh(exp)
    assert exp.status == "queued"
    assert exp.runs[0].status == "queued"
    assert exp.runs[0].progress == 0.0
    db.close()


def test_security_token_rate_limit_active_cap_and_payload_limit(isolated_db, monkeypatch):
    from app.configuration import Settings, settings
    from app.core.security import write_rate_limiter

    assert Settings(environment="production").docs_enabled is False
    assert Settings(environment="production", enable_docs=True).docs_enabled is True

    monkeypatch.setattr(settings, "api_access_token", "super-secret-demo-token")
    monkeypatch.setattr(settings, "rate_limit_requests_per_minute", 2)
    monkeypatch.setattr(settings, "max_active_experiments", 1)
    monkeypatch.setattr(settings, "use_external_worker", True)
    write_rate_limiter.reset()

    client = TestClient(app)

    # Read-only endpoints stay open even when API_ACCESS_TOKEN is active
    assert client.get("/api/v1/health").status_code == 200
    assert client.get("/api/v1/mazes").status_code == 200

    valid_maze = {
        "name": "Secured Maze",
        "rows": 4,
        "columns": 4,
        "start_position": [0, 0],
        "goal_position": [3, 3],
        "obstacles": [],
    }
    # Write without token -> 401
    assert client.post("/api/v1/mazes", json=valid_maze).status_code == 401

    # Write with token -> 201 (slot 1 of 2 RPM)
    headers = {"X-API-Key": "super-secret-demo-token"}
    r1 = client.post("/api/v1/mazes", json=valid_maze, headers=headers)
    assert r1.status_code == 201
    maze_id = r1.json()["id"]

    # Launch 1st experiment (slot 2 of 2 RPM, active count reaches 1)
    exp_payload = {
        "name": "Queued Cap Check",
        "maze_id": maze_id,
        "algorithms": [{"algorithm_id": "value_iteration", "parameters": {}}],
    }
    assert client.post("/api/v1/experiments", json=exp_payload, headers=headers).status_code == 201

    # 3rd write hits rate limit -> 429
    assert client.post("/api/v1/mazes", json=valid_maze, headers=headers).status_code == 429

    # Reset rate limiter to verify max_active_experiments cap -> 429
    write_rate_limiter.reset()
    assert client.post("/api/v1/experiments", json=exp_payload, headers=headers).status_code == 429

    # Oversized Content-Length -> 413
    assert client.post(
        "/api/v1/mazes",
        content=b"{}",
        headers={**headers, "Content-Type": "application/json", "Content-Length": str(2_000_000)},
    ).status_code == 413
