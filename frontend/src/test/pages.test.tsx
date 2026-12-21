import React from "react";
import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, waitFor, fireEvent } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { DashboardPage } from "../pages/DashboardPage";
import { ComparisonPage } from "../pages/ComparisonPage";
import { MazeBuilderPage } from "../pages/MazeBuilderPage";
import { SimulationLabPage } from "../pages/SimulationLabPage";
import { api } from "../services/api";

vi.mock("../services/api", () => ({
  api: {
    getHealth: vi.fn(),
    getMazes: vi.fn(),
    getMaze: vi.fn(),
    getAlgorithms: vi.fn(),
    getExperimentStats: vi.fn(),
    getExperiments: vi.fn(),
    getExperimentsPaginated: vi.fn(),
    getExperiment: vi.fn(),
    getExperimentResults: vi.fn(),
    createExperiment: vi.fn(),
    validateMaze: vi.fn(),
    generateMaze: vi.fn(),
    createMaze: vi.fn(),
    updateMaze: vi.fn(),
    getExportUrl: vi.fn(() => "/api/v1/experiments/1/export?format=csv"),
  },
}));

describe("Pages Integration & State Workflows", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("renders DashboardPage with completed experiment stats from backend", async () => {
    (api.getMazes as any).mockResolvedValue([
      {
        id: 1,
        name: "AI630 Benchmark 8x8",
        rows: 8,
        columns: 8,
        start_position: [0, 0],
        goal_position: [7, 7],
        obstacles: [],
        movement_dynamics: { intended_prob: 0.8, slip_left_prob: 0.1, slip_right_prob: 0.1 },
        rewards: { step_reward: -1, goal_reward: 100, collision_penalty: -10 },
      },
    ]);
    (api.getExperimentStats as any).mockResolvedValue({
      total: 36,
      completed: 35,
      running: 0,
      queued: 0,
      failed: 1,
      cancelled: 0,
    });
    (api.getAlgorithms as any).mockResolvedValue({
      count: 6,
      algorithms: [{ id: "value_iteration" }, { id: "policy_iteration" }, { id: "q_learning" }, { id: "sarsa" }, { id: "dyna_q" }, { id: "monte_carlo" }],
    });

    render(
      <MemoryRouter>
        <DashboardPage />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText("35")).toBeInTheDocument();
    });
    expect(screen.getByText("36 total logged")).toBeInTheDocument();
    expect(screen.getByText("6")).toBeInTheDocument();
  });

  it("polls ComparisonPage while running and displays error banner cleanly on failure", async () => {
    (api.getExperiment as any).mockResolvedValueOnce({
      id: 77,
      name: "Live Exp",
      maze_snapshot: {
        name: "8x8",
        rows: 8,
        columns: 8,
        start_position: [0, 0],
        goal_position: [7, 7],
        obstacles: [],
        movement_dynamics: { intended_prob: 0.8, slip_left_prob: 0.1, slip_right_prob: 0.1 },
        rewards: { step_reward: -1, goal_reward: 100, collision_penalty: -10 },
      },
      configuration: {},
      random_seeds: [42],
      status: "running",
      created_at: "2026-12-21T00:00:00Z",
      runs: [
        {
          id: 1,
          experiment_id: 77,
          algorithm_identifier: "q_learning",
          algorithm_configuration: {},
          status: "running",
          progress: 50,
          planning_or_training_duration: 0,
          created_at: "2026-12-21T00:00:00Z",
        },
      ],
    });
    (api.getExperimentResults as any).mockResolvedValue({
      experiment_id: 77,
      experiment_name: "Live Exp",
      maze_name: "8x8",
      status: "running",
      random_seeds: [42],
      metrics_table: [],
      insights: [],
      training_curves: {},
      convergence_data: {},
    });

    render(
      <MemoryRouter initialEntries={["/compare/77"]}>
        <Routes>
          <Route path="/compare/:id" element={<ComparisonPage />} />
        </Routes>
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByTestId("experiment-running-banner")).toBeInTheDocument();
    });

    // Error state check
    (api.getExperiment as any).mockRejectedValueOnce(new Error("Experiment not found"));
    render(
      <MemoryRouter initialEntries={["/compare/999"]}>
        <Routes>
          <Route path="/compare/:id" element={<ComparisonPage />} />
        </Routes>
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText("Failed to Load Experiment")).toBeInTheDocument();
    });
  });

  it("renders MazeBuilderPage and validates seed input on SimulationLabPage", async () => {
    (api.validateMaze as any).mockResolvedValue({
      is_valid: true,
      errors: [],
      is_reachable: true,
      shortest_path_length: 14,
      reachable_cells_count: 56,
      total_cells: 64,
      obstacle_count: 8,
    });
    (api.getMazes as any).mockResolvedValue([]);
    (api.getAlgorithms as any).mockResolvedValue({
      count: 1,
      algorithms: [
        {
          id: "q_learning",
          name: "Q-Learning",
          category: "Model-Free RL",
          type: "model_free_off_policy",
          description: "TD Control",
          default_parameters: { alpha: 0.1, gamma: 0.95, epsilon: 0.3, episodes: 400 },
        },
      ],
    });

    render(
      <MemoryRouter>
        <MazeBuilderPage />
      </MemoryRouter>
    );
    expect(screen.getByText("Autonomous Maze Builder")).toBeInTheDocument();

    render(
      <MemoryRouter>
        <SimulationLabPage />
      </MemoryRouter>
    );
    await waitFor(() => {
      expect(screen.getByText("Q-Learning")).toBeInTheDocument();
    });

    const seedInput = screen.getByLabelText("Seeds:");
    fireEvent.change(seedInput, { target: { value: "invalid-seed" } });
    fireEvent.click(screen.getByText(/Run Simulation/));
    expect(screen.getByText(/Enter valid non-negative integer seeds/)).toBeInTheDocument();
  });
});
