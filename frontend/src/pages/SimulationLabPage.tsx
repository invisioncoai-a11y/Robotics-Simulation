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
import { QTableViewer } from "../features/simulation/QTableViewer";
import { IterationSnapshotViewer } from "../features/simulation/IterationSnapshotViewer";
import { AlgorithmSelectorCard } from "../features/algorithms/AlgorithmSelectorCard";
import { useMazeEditorStore } from "../stores/mazeEditorStore";
import { useSimulationPlaybackStore } from "../stores/simulationPlaybackStore";
import { api } from "../services/api";
import { Maze, AlgorithmMetadata, Experiment, AlgorithmRun, CellCoordinate } from "../types";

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

const formatAlgorithmCategory = (id?: string): string => {
  if (!id) return "Interactive Simulation";
  if (id === "value_iteration" || id === "policy_iteration") return "Dynamic Programming (Planning)";
  if (id === "dyna_q") return "Integrated Planning & Learning";
  return "Model-Free Reinforcement Learning";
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
  const [selectedSeedKey, setSelectedSeedKey] = React.useState<string | null>(null);
  const [selectedSnapshotIndex, setSelectedSnapshotIndex] = React.useState<number | null>(null);
  const [selectedQCell, setSelectedQCell] = React.useState<CellCoordinate | null>(null);
  const [seedInput, setSeedInput] = React.useState<string>("42");
  const [seedError, setSeedError] = React.useState<string | null>(null);
  const [progress, setProgress] = React.useState<number>(0);
  const [executionError, setExecutionError] = React.useState<string | null>(null);
  const pollRef = React.useRef<ReturnType<typeof setInterval> | null>(null);

  React.useEffect(() => {
    return () => {
      if (pollRef.current) clearInterval(pollRef.current);
    };
  }, []);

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

  const parseSeeds = (raw: string): number[] | null => {
    const parts = raw
      .split(",")
      .map((s) => s.trim())
      .filter(Boolean);
    if (parts.length === 0) return null;
    const nums: number[] = [];
    for (const p of parts) {
      if (!/^-?\d+$/.test(p)) return null;
      const n = parseInt(p, 10);
      if (n < 0 || n > 1000000) return null;
      if (!nums.includes(n)) nums.push(n);
    }
    return nums.slice(0, 10);
  };

  const handleRunSimulation = async () => {
    if (selectedAlgoIds.length === 0) return;
    const parsedSeeds = parseSeeds(seedInput);
    if (!parsedSeeds) {
      setSeedError("Enter valid non-negative integer seeds (comma-separated, e.g. 42 or 42, 123, 999).");
      return;
    }
    setSeedError(null);
    setIsExecuting(true);
    setProgress(10);
    setExecutionError(null);
    setSelectedSnapshotIndex(null);
    setSelectedSeedKey(null);
    if (pollRef.current) clearInterval(pollRef.current);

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
        random_seeds: parsedSeeds,
        evaluation_episodes: 50,
      };

      const exp = await api.createExperiment(payload);
      setActiveExperiment(exp);

      // Poll experiment progress
      pollRef.current = setInterval(async () => {
        try {
          const updated = await api.getExperiment(exp.id);
          setActiveExperiment(updated);

          const completedRuns = updated.runs.filter((r) => r.status === "completed").length;
          const prog = Math.min(95, Math.round((completedRuns / updated.runs.length) * 100));
          setProgress(prog);

          if (updated.status === "completed") {
            if (pollRef.current) clearInterval(pollRef.current);
            setIsExecuting(false);
            setProgress(100);

            // Load first run's trajectory into player
            const firstCompleted = updated.runs.find((r) => r.evaluation_result?.sample_trajectory);
            if (firstCompleted?.evaluation_result?.sample_trajectory) {
              setTrajectory(firstCompleted.evaluation_result.sample_trajectory);
              setActiveRunIndex(updated.runs.indexOf(firstCompleted));
              const repSeed = firstCompleted.evaluation_result?.result_statistics?.representative_seed;
              setSelectedSeedKey(repSeed !== undefined ? String(repSeed) : null);
              setSelectedSnapshotIndex(null);
            }
          } else if (updated.status === "failed" || updated.status === "cancelled") {
            if (pollRef.current) clearInterval(pollRef.current);
            setIsExecuting(false);
            setExecutionError(updated.error_message || `Experiment ${updated.status}.`);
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

  // Determine current active run & active seed artifact
  const activeRun: AlgorithmRun | undefined = activeExperiment?.runs?.[activeRunIndex];
  const availableSeedKeys = activeRun?.seed_artifacts ? Object.keys(activeRun.seed_artifacts) : [];
  const effectiveSeedKey =
    selectedSeedKey && activeRun?.seed_artifacts?.[selectedSeedKey]
      ? selectedSeedKey
      : activeRun?.evaluation_result?.result_statistics?.representative_seed !== undefined
      ? String(activeRun.evaluation_result.result_statistics.representative_seed)
      : availableSeedKeys[0] || null;

  const activeSeedArtifact =
    effectiveSeedKey && activeRun?.seed_artifacts
      ? activeRun.seed_artifacts[effectiveSeedKey]
      : null;

  const activeDiag = activeSeedArtifact?.diagnostic_summary || activeRun?.diagnostic_summary;
  const activeSnapshots = activeDiag?.snapshots || [];
  const activeSnapshot =
    selectedSnapshotIndex !== null &&
    selectedSnapshotIndex >= 0 &&
    selectedSnapshotIndex < activeSnapshots.length
      ? activeSnapshots[selectedSnapshotIndex]
      : null;

  const displayedPolicy = activeSnapshot
    ? activeSnapshot.policy
    : activeSeedArtifact?.policy || activeRun?.policy;
  const displayedValueTable = activeSnapshot
    ? activeSnapshot.values
    : activeSeedArtifact?.value_table || activeRun?.value_table;
  const displayedQTable = activeSeedArtifact?.q_table || activeRun?.q_table;
  const displayedSeedNumber =
    activeSeedArtifact?.seed ??
    activeRun?.evaluation_result?.result_statistics?.representative_seed ??
    (activeExperiment?.random_seeds?.length === 1 ? activeExperiment.random_seeds[0] : null);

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

        {/* Launch Execution Bar & Seed Selector */}
        <div className="pt-2 flex flex-col sm:flex-row items-stretch sm:items-center justify-between gap-3 border-t border-border/50">
          <div className="flex flex-col sm:flex-row sm:items-center gap-3">
            <div className="text-xs text-muted-foreground">
              {selectedAlgoIds.length} algorithm{selectedAlgoIds.length === 1 ? "" : "s"} selected.
            </div>
            <div className="flex items-center gap-2">
              <label htmlFor="sim-seeds-input" className="text-xs font-mono text-muted-foreground shrink-0">
                Seeds:
              </label>
              <input
                id="sim-seeds-input"
                type="text"
                value={seedInput}
                onChange={(e) => setSeedInput(e.target.value)}
                placeholder="42 or 42, 123, 999"
                className="w-40 px-2.5 py-1 rounded bg-secondary border border-border text-foreground font-mono text-xs focus:outline-none focus:ring-1 focus:ring-cyan-500"
              />
            </div>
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

        {seedError && (
          <div className="p-2.5 rounded-lg bg-amber-500/10 border border-amber-500/20 text-amber-300 text-xs">
            {seedError}
          </div>
        )}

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
          {/* Algorithm Run Switcher Tabs & Seed Switcher */}
          {activeExperiment && (activeExperiment.runs.length > 0) && (
            <div className="flex flex-wrap items-center justify-between gap-2 p-2 rounded-xl bg-card border border-border">
              <div className="flex items-center gap-1 overflow-x-auto">
                {activeExperiment.runs.map((run, idx) => (
                  <button
                    key={run.id}
                    onClick={() => {
                      setActiveRunIndex(idx);
                      setSelectedSnapshotIndex(null);
                      const repSeed = run.evaluation_result?.result_statistics?.representative_seed;
                      const nextSeedKey = repSeed !== undefined ? String(repSeed) : null;
                      setSelectedSeedKey(nextSeedKey);
                      const traj =
                        (nextSeedKey && run.seed_artifacts?.[nextSeedKey]?.sample_trajectory) ||
                        run.evaluation_result?.sample_trajectory;
                      if (traj) setTrajectory(traj);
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

              <div className="flex items-center gap-2 shrink-0">
                {availableSeedKeys.length > 1 && (
                  <select
                    aria-label="Inspect seed artifact"
                    value={effectiveSeedKey || ""}
                    onChange={(e) => {
                      const sk = e.target.value;
                      setSelectedSeedKey(sk);
                      setSelectedSnapshotIndex(null);
                      const traj = activeRun?.seed_artifacts?.[sk]?.sample_trajectory;
                      if (traj) setTrajectory(traj);
                    }}
                    className="px-2.5 py-1.5 rounded-lg bg-secondary border border-border text-xs font-mono text-foreground"
                  >
                    {availableSeedKeys.map((sk) => (
                      <option key={sk} value={sk}>
                        Seed {sk}
                      </option>
                    ))}
                  </select>
                )}

                {activeExperiment.runs.length > 1 && (
                  <button
                    onClick={() => navigate(`/compare/${activeExperiment.id}`)}
                    className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-indigo-500/15 hover:bg-indigo-500/25 border border-indigo-500/30 text-indigo-300 text-xs font-semibold transition-colors"
                  >
                    <BarChart2 className="h-3.5 w-3.5" />
                    <span>Compare All Side-by-Side</span>
                  </button>
                )}
              </div>
            </div>
          )}

          {/* Intermediate Iteration Snapshot Scrubber for VI / PI */}
          {activeSnapshots.length > 0 && (
            <IterationSnapshotViewer
              snapshots={activeSnapshots}
              algorithmName={activeDiag?.algorithm || formatAlgorithmName(activeRun?.algorithm_identifier || "")}
              selectedSnapshotIndex={selectedSnapshotIndex}
              onSelectSnapshotIndex={setSelectedSnapshotIndex}
              threshold={activeDiag?.theta ?? activeDiag?.theta_eval}
              converged={activeDiag?.converged ?? activeDiag?.policy_stable}
            />
          )}

          <GridCanvas
            interactive={false}
            robotPosition={currentRobotPos}
            visitedCells={visitedCells}
            pathCells={pathCells}
            policy={displayedPolicy}
            valueTable={displayedValueTable}
            showPolicyArrows={showPolicy}
            showValues={showValues}
            highlightedCell={selectedQCell}
            onCellClick={(r, c) => setSelectedQCell([r, c])}
          />

          <PlaybackControls />
        </div>

        {/* Right Column: Statistics & Live Diagnostics */}
        <div className="lg:col-span-1">
          <SimulationStatsPanel
            algorithmName={
              activeDiag?.algorithm ||
              (activeRun?.algorithm_identifier ? formatAlgorithmName(activeRun.algorithm_identifier) : "Interactive Simulation")
            }
            category={formatAlgorithmCategory(activeRun?.algorithm_identifier)}
            evaluationResult={activeRun?.evaluation_result}
          />
        </div>
      </div>

      {/* Action-Value Q-Table Inspector */}
      {activeRun && (
        <QTableViewer
          rows={rows}
          columns={columns}
          startPosition={start_position}
          goalPosition={goal_position}
          obstacles={obstacles}
          qTable={displayedQTable}
          selectedCell={selectedQCell}
          onSelectCell={setSelectedQCell}
          seed={displayedSeedNumber}
          algorithmName={activeDiag?.algorithm || formatAlgorithmName(activeRun.algorithm_identifier)}
        />
      )}
    </div>
  );
};

