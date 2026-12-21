import React from "react";
import { describe, it, expect, vi } from "vitest";
import { render, screen, fireEvent } from "@testing-library/react";
import { SimulationStatsPanel } from "../features/simulation/SimulationStatsPanel";
import { QTableViewer } from "../features/simulation/QTableViewer";
import { IterationSnapshotViewer } from "../features/simulation/IterationSnapshotViewer";
import { PlaybackControls } from "../features/simulation/PlaybackControls";
import { AlgorithmSelectorCard } from "../features/algorithms/AlgorithmSelectorCard";
import { ComparisonDashboard } from "../features/comparison/ComparisonDashboard";
import { useSimulationPlaybackStore } from "../stores/simulationPlaybackStore";
import { Experiment, ComparisonResponse } from "../types";

describe("Simulation & Visualization Components", () => {
  it("renders collision_rate directly as percentage without double x100 multiplication", () => {
    render(
      <SimulationStatsPanel
        algorithmName="Value Iteration"
        category="Dynamic Programming (Planning)"
        evaluationResult={{
          success_rate: 100,
          average_path_length: 17.09,
          average_cumulative_reward: 74.43,
          collision_rate: 6.16,
          evaluation_episodes: 50,
        }}
      />
    );
    expect(screen.getByText("6.16%")).toBeInTheDocument();
    expect(screen.queryByText("616.0%")).not.toBeInTheDocument();
  });

  it("renders QTableViewer with 4 actions, best action highlight, cell selection, and empty state", () => {
    const qTable = {
      "0,0": { "0": -5.0, "1": 89.0, "2": -2.0, "3": -4.0 },
      "0,1": { "0": 1.0, "1": 100.0, "2": 2.0, "3": 3.0 },
    };

    const { rerender } = render(
      <QTableViewer
        rows={2}
        columns={2}
        startPosition={[0, 0]}
        goalPosition={[1, 1]}
        obstacles={[[1, 0]]}
        qTable={qTable}
        seed={42}
        algorithmName="Q-Learning"
      />
    );

    expect(screen.getByTestId("q-table-seed-badge")).toHaveTextContent("Seed: 42");
    expect(screen.getByTestId("q-cell-action-RIGHT")).toHaveTextContent("89.0000");
    expect(screen.getByTestId("q-cell-action-RIGHT")).toHaveTextContent("MAX");

    // Click row [0, 1]
    fireEvent.click(screen.getByText("[0, 1]"));
    expect(screen.getByTestId("q-selected-cell")).toHaveTextContent("[0, 1]");
    expect(screen.getByTestId("q-cell-action-RIGHT")).toHaveTextContent("100.0000");

    // Empty Q-table state (e.g. Value Iteration)
    rerender(
      <QTableViewer
        rows={2}
        columns={2}
        startPosition={[0, 0]}
        goalPosition={[1, 1]}
        obstacles={[]}
        qTable={null}
        algorithmName="Value Iteration"
      />
    );
    expect(screen.getByTestId("q-table-empty")).toBeInTheDocument();
  });

  it("navigates intermediate snapshots via prev/next controls in IterationSnapshotViewer", () => {
    const onSelect = vi.fn();
    const snapshots = [
      { iteration: 0, delta: null, values: { "0,0": 0 }, policy: { "0,0": 0 } },
      { iteration: 1, delta: 50.5, values: { "0,0": 40.2 }, policy: { "0,0": 1 } },
      { iteration: 5, delta: 0.00001, values: { "0,0": 89.0 }, policy: { "0,0": 1 }, is_final: true },
    ];

    render(
      <IterationSnapshotViewer
        snapshots={snapshots}
        algorithmName="Value Iteration"
        selectedSnapshotIndex={1}
        onSelectSnapshotIndex={onSelect}
        threshold={0.0001}
        converged={true}
      />
    );

    expect(screen.getByTestId("snapshot-iteration-label")).toHaveTextContent("Iteration 1");
    expect(screen.getByText("Intermediate Sweep")).toBeInTheDocument();
    fireEvent.click(screen.getByTestId("snapshot-prev-btn"));
    expect(onSelect).toHaveBeenCalledWith(0);
    fireEvent.click(screen.getByTestId("snapshot-next-btn"));
    expect(onSelect).toHaveBeenCalledWith(2);
  });

  it("controls simulation playback step forward/backward and toggle play", () => {
    useSimulationPlaybackStore.getState().setTrajectory([
      { step: 0, state: [0, 0], action: 1, next_state: [0, 1], reward: -1, collision: false, done: false },
      { step: 1, state: [0, 1], action: 1, next_state: [0, 2], reward: 100, collision: false, done: true },
    ]);

    render(<PlaybackControls />);
    expect(screen.getByText("1 / 2")).toBeInTheDocument();
    fireEvent.click(screen.getByTitle("Step Forward"));
    expect(screen.getByText("2 / 2")).toBeInTheDocument();
    fireEvent.click(screen.getByText("Play Simulation"));
    expect(screen.getByText("Pause")).toBeInTheDocument();
    useSimulationPlaybackStore.getState().setIsPlaying(false);
  });

  it("toggles selection and updates hyperparameters in AlgorithmSelectorCard", () => {
    const onToggle = vi.fn();
    const onConfigChange = vi.fn();
    render(
      <AlgorithmSelectorCard
        metadata={{
          id: "q_learning",
          name: "Q-Learning",
          category: "Model-Free RL",
          type: "model_free_off_policy",
          description: "Off-policy TD",
          default_parameters: { gamma: 0.95, alpha: 0.1, epsilon: 0.3, episodes: 400, is_decaying: true },
        }}
        selected={true}
        onToggle={onToggle}
        config={{ gamma: 0.95, alpha: 0.1, epsilon: 0.3, episodes: 400, is_decaying: true }}
        onConfigChange={onConfigChange}
      />
    );

    fireEvent.click(screen.getByText("Q-Learning"));
    expect(onToggle).toHaveBeenCalled();

    fireEvent.click(screen.getByTitle("Configure Parameters"));
    expect(screen.getByText("Hyperparameters")).toBeInTheDocument();
  });

  it("renders ComparisonDashboard with convergence chart, actual episodes, and Q-table", () => {
    const experiment: Experiment = {
      id: 10,
      name: "Test Comparison",
      maze_snapshot: {
        name: "3x3",
        rows: 3,
        columns: 3,
        start_position: [0, 0],
        goal_position: [2, 2],
        obstacles: [[1, 1]],
        movement_dynamics: { intended_prob: 0.8, slip_left_prob: 0.1, slip_right_prob: 0.1 },
        rewards: { step_reward: -1, goal_reward: 100, collision_penalty: -10 },
      },
      configuration: {},
      random_seeds: [42, 123],
      status: "completed",
      created_at: "2026-12-21T00:00:00Z",
      runs: [
        {
          id: 1,
          experiment_id: 10,
          algorithm_identifier: "value_iteration",
          algorithm_configuration: { gamma: 0.95, theta: 0.0001 },
          status: "completed",
          progress: 100,
          planning_or_training_duration: 0.02,
          diagnostic_summary: {
            algorithm: "Value Iteration",
            theta: 0.0001,
            converged: true,
            snapshots: [{ iteration: 0, delta: null, values: { "0,0": 0 }, policy: { "0,0": 1 }, is_final: true }],
          },
          evaluation_result: {
            success_rate: 100,
            average_path_length: 4,
            average_cumulative_reward: 97,
            collision_rate: 2.5,
            evaluation_episodes: 50,
            sample_trajectory: [{ step: 0, state: [0, 0], action: 1, next_state: [0, 1], reward: -1, collision: false, done: false }],
          },
          created_at: "2026-12-21T00:00:00Z",
        },
        {
          id: 2,
          experiment_id: 10,
          algorithm_identifier: "q_learning",
          algorithm_configuration: { alpha: 0.1, gamma: 0.95, epsilon: 0.3, episodes: 400 },
          status: "completed",
          progress: 100,
          planning_or_training_duration: 0.5,
          q_table: { "0,0": { "0": 1, "1": 80, "2": 2, "3": 3 } },
          evaluation_result: {
            success_rate: 100,
            average_path_length: 4.2,
            average_cumulative_reward: 95,
            collision_rate: 3.1,
            evaluation_episodes: 50,
            sample_trajectory: [{ step: 0, state: [0, 0], action: 1, next_state: [0, 1], reward: -1, collision: false, done: false }],
          },
          created_at: "2026-12-21T00:00:00Z",
        },
      ],
    };

    const comparison: ComparisonResponse = {
      experiment_id: 10,
      experiment_name: "Test Comparison",
      maze_name: "3x3",
      status: "completed",
      random_seeds: [42, 123],
      metrics_table: [
        {
          algorithm_identifier: "value_iteration",
          run_id: 1,
          algorithm_name: "Value Iteration",
          category: "Planning (Dynamic Programming)",
          success_rate: 100,
          average_path_length: 4,
          average_cumulative_reward: 97,
          collision_rate: 2.5,
          execution_duration: 0.02,
          evaluation_duration: 0.01,
        },
        {
          algorithm_identifier: "q_learning",
          run_id: 2,
          algorithm_name: "Q-Learning",
          category: "Model-Free Reinforcement Learning",
          success_rate: 100,
          average_path_length: 4.2,
          average_cumulative_reward: 95,
          collision_rate: 3.1,
          execution_duration: 0.5,
          evaluation_duration: 0.01,
        },
      ],
      insights: ["Safety & Collision Avoidance: Value Iteration exhibited the lowest collision rate (2.5%)."],
      training_curves: {
        "Q-Learning": [
          { episode: 1, cumulative_reward: -100, steps: 50, collisions: 5, success: false },
          { episode: 400, cumulative_reward: 95, steps: 4, collisions: 0, success: true },
        ],
      },
      convergence_data: {
        "Value Iteration": [
          { iteration: 1, delta: 80 },
          { iteration: 2, delta: 0.00001 },
        ],
      },
      convergence_meta: {
        "Value Iteration": { algorithm: "Value Iteration", converged: true, threshold: 0.0001, iterations: 2, final_delta: 0.00001 },
      },
    };

    render(<ComparisonDashboard experiment={experiment} comparison={comparison} />);
    expect(screen.getByText("[42, 123]")).toBeInTheDocument();
    expect(screen.getByText("2.50%")).toBeInTheDocument();
    expect(screen.getByTestId("convergence-chart-panel")).toBeInTheDocument();
    expect(screen.getByTestId("iteration-snapshot-viewer")).toBeInTheDocument();
  });
});
