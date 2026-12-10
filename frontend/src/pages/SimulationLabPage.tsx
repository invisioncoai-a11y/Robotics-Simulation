import React from "react";
import { useSearchParams, useNavigate } from "react-router-dom";
import {
  PlaySquare,
  Sparkles,
  Bot,
  Grid,
  CheckSquare,
  Square,
  BarChart2,
  RefreshCw,
} from "lucide-react";
import { GridCanvas } from "../features/maze-editor/GridCanvas";
import { PlaybackControls } from "../features/simulation/PlaybackControls";
import { SimulationStatsPanel } from "../features/simulation/SimulationStatsPanel";
import { AlgorithmSelectorCard } from "../features/algorithms/AlgorithmSelectorCard";
import { useMazeEditorStore } from "../stores/mazeEditorStore";
import { useSimulationPlaybackStore } from "../stores/simulationPlaybackStore";
import { api } from "../services/api";
import { Maze, AlgorithmMetadata, Experiment, AlgorithmRun } from "../types";

const formatAlgorithmName = (id: string): string => {
  const map: Record<string, string> = {
    value_iteration: "Value Iteration",
    policy_iteration: "Policy Iteration",
    q_learning: "Q-Learning",
    sarsa: "SARSA",
    dyna_q: "Dyna-Q",
    monte_carlo: "Monte Carlo",
  };
  return map[id] || id.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase());
};

export const SimulationLabPage: React.FC = () => {
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();
  const mazeIdParam = searchParams.get("maze_id");

  const {
    rows,
    columns,
    start_position,
    goal_position,
    obstacles,
    movement_dynamics,
    rewards,
    loadMaze,
  } = useMazeEditorStore();

  const {
    trajectory,
    currentStepIndex,
    showPolicy,
    showValues,
    showPath,
    setTrajectory,
  } = useSimulationPlaybackStore();

  const [mazes, setMazes] = React.useState<Maze[]>([]);
  const [algorithms, setAlgorithms] = React.useState<AlgorithmMetadata[]>([]);
  const [selectedAlgoIds, setSelectedAlgoIds] = React.useState<string[]>(["q_learning"]);
  const [algoConfigs, setAlgoConfigs] = React.useState<Record<string, Record<string, any>>>({});

  // Active experiment execution state
  const [isExecuting, setIsExecuting] = React.useState(false);
  const [activeExperiment, setActiveExperiment] = React.useState<Experiment | null>(null);
  const [activeRunIndex, setActiveRunIndex] = React.useState<number>(0);
  const [progress, setProgress] = React.useState<number>(0);
  const [executionError, setExecutionError] = React.useState<string | null>(null);

  // Load available mazes & algorithms
  React.useEffect(() => {
    api.getMazes().then(setMazes).catch(console.error);
    api.getAlgorithms()
      .then((res) => {
        setAlgorithms(res.algorithms);
        const initialConfigs: Record<string, any> = {};
        for (const algo of res.algorithms) {
          initialConfigs[algo.id] = { ...algo.default_parameters };
        }
        setAlgoConfigs(initialConfigs);
      })
      .catch(console.error);
  }, []);

  // If maze_id passed in query string, load it
  React.useEffect(() => {
    if (mazeIdParam) {
      api.getMaze(parseInt(mazeIdParam))
        .then((m) => loadMaze(m))
        .catch(console.error);
    }
  }, [mazeIdParam, loadMaze]);

  const handleToggleAlgo = (id: string) => {
    setSelectedAlgoIds((prev) =>
      prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id]
    );
  };

  const handleSelectAll = () => {
    if (selectedAlgoIds.length === algorithms.length) {
      setSelectedAlgoIds([]);
    } else {
      setSelectedAlgoIds(algorithms.map((a) => a.id));
    }
  };

  const handleRunSimulation = async () => {
    if (selectedAlgoIds.length === 0) return;
    setIsExecuting(true);
    setProgress(10);
    setExecutionError(null);

    try {
      const payload = {
        name: `Simulation (${selectedAlgoIds.map((s) => s.replace("_", " ")).join(", ")})`,
        maze_definition: {
          name: "Active Simulation Maze",
          rows,
          columns,
          start_position,
          goal_position,
          obstacles,
          movement_dynamics,
          rewards,
        },
        algorithms: selectedAlgoIds.map((id) => ({
          algorithm_id: id,
          parameters: algoConfigs[id] || {},
        })),
        random_seeds: [42],
        evaluation_episodes: 50,
      };

      const exp = await api.createExperiment(payload);
      setActiveExperiment(exp);

      // Poll experiment progress
      const pollInterval = setInterval(async () => {
        try {
          const updated = await api.getExperiment(exp.id);
          setActiveExperiment(updated);

          const completedRuns = updated.runs.filter((r) => r.status === "completed").length;
          const prog = Math.min(95, Math.round((completedRuns / updated.runs.length) * 100));
          setProgress(prog);

          if (updated.status === "completed") {
            clearInterval(pollInterval);
            setIsExecuting(false);
            setProgress(100);

            // Load first run's trajectory into player
            const firstCompleted = updated.runs.find((r) => r.evaluation_result?.sample_trajectory);
            if (firstCompleted?.evaluation_result?.sample_trajectory) {
              setTrajectory(firstCompleted.evaluation_result.sample_trajectory);
              setActiveRunIndex(updated.runs.indexOf(firstCompleted));
            }
          } else if (updated.status === "failed") {
            clearInterval(pollInterval);
            setIsExecuting(false);
            setExecutionError(updated.error_message || "Experiment execution failed.");
          }
        } catch (err) {
          console.error("Polling error:", err);
        }
      }, 500);
    } catch (err: any) {
      setIsExecuting(false);
      setExecutionError(err.message || "Failed to start experiment.");
    }
  };

  // Determine current active run
  const activeRun: AlgorithmRun | undefined = activeExperiment?.runs?.[activeRunIndex];

  // Derive path coordinates from trajectory
  const pathCells = React.useMemo(() => {
    if (!trajectory || !showPath) return [];
    return trajectory.map((t) => t.state);
  }, [trajectory, showPath]);

  // Visited cells
  const visitedCells = React.useMemo(() => {
    if (!trajectory) return [];
    return trajectory.slice(0, currentStepIndex + 1).map((t) => t.state);
  }, [trajectory, currentStepIndex]);

  const currentRobotPos = trajectory[currentStepIndex]?.state || start_position;

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 p-5 rounded-xl bg-card border border-border">
        <div>
          <div className="flex items-center gap-2 mb-1">
            <span className="text-xs uppercase font-mono tracking-wider text-cyan-400 font-semibold">
              Robotics Simulation Laboratory
            </span>
          </div>
          <h1 className="text-xl font-bold text-foreground">
            Algorithm Execution &amp; Trajectory Replay
          </h1>
          <p className="text-xs text-muted-foreground mt-0.5">
            Train planning or learning agents on the active environment and analyze real movement policies.
          </p>
        </div>

        {/* Maze Selector Dropdown */}
        <div className="flex items-center gap-2">
          <Grid className="h-4 w-4 text-muted-foreground" />
          <select
            onChange={(e) => {
              const selectedId = parseInt(e.target.value);
              if (selectedId) {
                api.getMaze(selectedId).then(loadMaze).catch(console.error);
              }
            }}
            className="px-3 py-1.5 rounded-lg text-xs bg-secondary border border-border text-foreground font-medium focus:outline-none focus:ring-1 focus:ring-cyan-500"
            defaultValue=""
          >
            <option value="" disabled>
              Load Maze From Library...
            </option>
            {mazes.map((m) => (
              <option key={m.id} value={m.id}>
                {m.name} ({m.rows}×{m.columns})
              </option>
            ))}
          </select>
        </div>
      </div>

      {/* Algorithm Selection Suite */}
      <div className="p-5 rounded-xl bg-card border border-border space-y-4">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Bot className="h-4 w-4 text-cyan-400" />
            <h2 className="text-sm font-bold text-foreground">
              Select Algorithms to Simulate &amp; Compare
            </h2>
          </div>

          <button
            onClick={handleSelectAll}
            className="flex items-center gap-1.5 text-xs text-cyan-400 hover:underline font-medium"
          >
            {selectedAlgoIds.length === algorithms.length ? (
              <>
                <CheckSquare className="h-3.5 w-3.5" />
                <span>Deselect All</span>
              </>
            ) : (
              <>
                <Square className="h-3.5 w-3.5" />
                <span>Select All ({algorithms.length})</span>
              </>
            )}
          </button>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {algorithms.map((algo) => (
            <AlgorithmSelectorCard
              key={algo.id}
              metadata={algo}
              selected={selectedAlgoIds.includes(algo.id)}
              onToggle={() => handleToggleAlgo(algo.id)}
              config={algoConfigs[algo.id] || algo.default_parameters}
              onConfigChange={(newCfg) =>
                setAlgoConfigs((prev) => ({ ...prev, [algo.id]: newCfg }))
              }
            />
          ))}
        </div>

        {/* Launch Execution Bar */}
        <div className="pt-2 flex flex-col sm:flex-row items-center justify-between gap-3">
          <div className="text-xs text-muted-foreground">
            {selectedAlgoIds.length} algorithm{selectedAlgoIds.length === 1 ? "" : "s"} selected.
            Immutable maze definition will be evaluated fairly.
          </div>

          <button
            onClick={handleRunSimulation}
            disabled={isExecuting || selectedAlgoIds.length === 0}
            className="w-full sm:w-auto flex items-center justify-center gap-2 px-6 py-2.5 rounded-lg bg-cyan-500 hover:bg-cyan-400 text-slate-950 font-bold text-xs transition-colors shadow-lg shadow-cyan-500/20 disabled:opacity-40 disabled:cursor-not-allowed"
          >
            {isExecuting ? (
              <>
                <RefreshCw className="h-4 w-4 animate-spin" />
                <span>Training / Planning ({progress}%)...</span>
              </>
            ) : (
              <>
                <PlaySquare className="h-4 w-4" />
                <span>Run Simulation ({selectedAlgoIds.length})</span>
              </>
            )}
          </button>
        </div>

        {/* Execution Error Banner */}
        {executionError && (
          <div className="p-3 rounded-lg bg-rose-500/10 border border-rose-500/20 text-rose-300 text-xs">
            {executionError}
          </div>
        )}
      </div>

      {/* Main Simulation Viewport (Canvas + Replay Controls + Stats) */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 items-start">
        {/* Left Column: Grid Simulation + Playback Controls */}
        <div className="lg:col-span-2 space-y-4">
          {/* Algorithm Run Switcher Tabs (if multi-algorithm) */}
          {activeExperiment && activeExperiment.runs.length > 1 && (
            <div className="flex items-center justify-between p-2 rounded-xl bg-card border border-border">
              <div className="flex items-center gap-1 overflow-x-auto">
                {activeExperiment.runs.map((run, idx) => (
                  <button
                    key={run.id}
                    onClick={() => {
                      setActiveRunIndex(idx);
                      if (run.evaluation_result?.sample_trajectory) {
                        setTrajectory(run.evaluation_result.sample_trajectory);
                      }
                    }}
                    className={`px-3 py-1.5 rounded-lg text-xs font-semibold transition-all ${
                      activeRunIndex === idx
                        ? "bg-cyan-500 text-slate-950 shadow-md shadow-cyan-500/20"
                        : "text-muted-foreground hover:text-foreground hover:bg-secondary"
                    }`}
                  >
                    {run.diagnostic_summary?.algorithm || formatAlgorithmName(run.algorithm_identifier)}
                  </button>
                ))}
              </div>

              <button
                onClick={() => navigate(`/compare/${activeExperiment.id}`)}
                className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-indigo-500/15 hover:bg-indigo-500/25 border border-indigo-500/30 text-indigo-300 text-xs font-semibold transition-colors shrink-0"
              >
                <BarChart2 className="h-3.5 w-3.5" />
                <span>Compare All Side-by-Side</span>
              </button>
            </div>
          )}

          <GridCanvas
            interactive={false}
            robotPosition={currentRobotPos}
            visitedCells={visitedCells}
            pathCells={pathCells}
            policy={activeRun?.policy}
            valueTable={activeRun?.value_table}
            showPolicyArrows={showPolicy}
            showValues={showValues}
          />

          <PlaybackControls />
        </div>

        {/* Right Column: Statistics & Live Diagnostics */}
        <div className="lg:col-span-1">
          <SimulationStatsPanel
            algorithmName={
              activeRun?.diagnostic_summary?.algorithm ||
              (activeRun?.algorithm_identifier ? activeRun.algorithm_identifier.replace("_", " ") : "Interactive Simulation")
            }
            category={
              activeRun?.algorithm_identifier?.includes("iteration")
                ? "Dynamic Programming (Planning)"
                : "Model-Free Reinforcement Learning"
            }
            evaluationResult={activeRun?.evaluation_result}
          />
        </div>
      </div>
    </div>
  );
};

