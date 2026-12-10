import React from "react";
import {
  BarChart,
  Bar,
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
} from "recharts";
import {
  Trophy,
  Download,
  CheckCircle2,
  Sparkles,
  Bot,
  Play,
  Pause,
  RotateCcw,
} from "lucide-react";
import { Experiment, ComparisonResponse, AlgorithmRun } from "../../types";
import { api } from "../../services/api";

interface ComparisonDashboardProps {
  experiment: Experiment;
  comparison: ComparisonResponse;
}

export const ComparisonDashboard: React.FC<ComparisonDashboardProps> = ({
  experiment,
  comparison,
}) => {
  const [activeStep, setActiveStep] = React.useState(0);
  const [isPlaying, setIsPlaying] = React.useState(false);
  const [playbackSpeed, setPlaybackSpeed] = React.useState(1);

  const snapshot = experiment.maze_snapshot;
  const rows = snapshot.rows;
  const columns = snapshot.columns;
  const obstacles = React.useMemo(
    () => new Set(snapshot.obstacles.map(([r, c]) => `${r},${c}`)),
    [snapshot]
  );

  const CURVE_COLORS = ["#06b6d4", "#6366f1", "#10b981", "#f59e0b", "#ec4899", "#8b5cf6", "#14b8a6"];

  const getRunLabel = (run: AlgorithmRun) => {
    const cfg = run.algorithm_configuration || {};
    const base = run.diagnostic_summary?.algorithm || run.algorithm_identifier.replace("_", " ");
    if ("epsilon" in cfg) {
      if (cfg.is_decaying) return `${base} (decay ε=${cfg.epsilon})`;
      return `${base} (ε=${cfg.epsilon})`;
    }
    if ("planning_steps" in cfg) return `${base} (k=${cfg.planning_steps})`;
    if ("alpha" in cfg) return `${base} (α=${cfg.alpha})`;
    if ("gamma" in cfg) return `${base} (γ=${cfg.gamma})`;
    return base;
  };

  // Extract trajectories for each run by unique run.id
  const runTrajectories = React.useMemo(() => {
    const map: Record<string | number, any[]> = {};
    for (const run of experiment.runs) {
      if (run.evaluation_result?.sample_trajectory) {
        map[run.id] = run.evaluation_result.sample_trajectory;
        map[run.algorithm_identifier] = run.evaluation_result.sample_trajectory;
      }
    }
    return map;
  }, [experiment]);

  const maxTrajectoryLen = React.useMemo(() => {
    let maxLen = 0;
    for (const traj of Object.values(runTrajectories)) {
      if (traj.length > maxLen) maxLen = traj.length;
    }
    return maxLen;
  }, [runTrajectories]);

  // Synchronized playback timer
  React.useEffect(() => {
    if (!isPlaying) return;
    const intervalMs = Math.round(500 / playbackSpeed);
    const timer = setInterval(() => {
      setActiveStep((prev) => {
        if (prev < maxTrajectoryLen - 1) {
          return prev + 1;
        } else {
          setIsPlaying(false);
          return prev;
        }
      });
    }, intervalMs);
    return () => clearInterval(timer);
  }, [isPlaying, playbackSpeed, maxTrajectoryLen]);

  const handleExport = (format: "json" | "csv") => {
    window.open(api.getExportUrl(experiment.id, format), "_blank");
  };

  // Prepare chart datasets
  const metricsBarData = comparison.metrics_table.map((m) => ({
    name: m.algorithm_name,
    "Success Rate (%)": m.success_rate,
    "Avg Path Length": m.average_path_length,
    "Avg Reward": m.average_cumulative_reward,
    "Time (s)": m.execution_duration,
  }));

  // Learning curves data
  const learningCurveData = React.useMemo(() => {
    const keys = Object.keys(comparison.training_curves);
    if (keys.length === 0) return [];

    // Find max episodes
    const maxEp = Math.max(
      ...keys.map((k) => comparison.training_curves[k].length)
    );

    const merged = [];
    for (let i = 0; i < maxEp; i++) {
      const point: any = { episode: i + 1 };
      for (const k of keys) {
        const item = comparison.training_curves[k][i];
        if (item) {
          point[k] = item.cumulative_reward;
        }
      }
      merged.push(point);
    }
    return merged;
  }, [comparison.training_curves]);

  const runsCount = experiment.runs.length;
  const gridLayoutClass =
    runsCount === 1
      ? "grid-cols-1 max-w-xl mx-auto"
      : runsCount === 2
      ? "grid-cols-1 md:grid-cols-2"
      : "grid-cols-1 md:grid-cols-2 lg:grid-cols-2";

  return (
    <div className="space-y-8">
      {/* Header & Export Controls */}
      <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 p-5 rounded-xl bg-card border border-border">
        <div>
          <div className="flex items-center gap-2 mb-1">
            <span className="text-xs uppercase font-mono tracking-wider text-cyan-400 font-semibold">
              Experiment Comparison Dashboard
            </span>
            <span className="text-xs text-muted-foreground">• #{experiment.id}</span>
          </div>
          <h1 className="text-xl font-bold text-foreground">{experiment.name}</h1>
          <p className="text-xs text-muted-foreground mt-0.5">
            Maze: <strong className="text-foreground">{snapshot.name}</strong> ({rows}×{columns}) — {experiment.runs.length} algorithms evaluated
          </p>
        </div>

        <div className="flex items-center gap-2">
          <button
            onClick={() => handleExport("json")}
            className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-border bg-secondary hover:bg-muted text-muted-foreground hover:text-foreground text-xs font-medium transition-colors"
          >
            <Download className="h-3.5 w-3.5" />
            <span>Export JSON</span>
          </button>
          <button
            onClick={() => handleExport("csv")}
            className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-cyan-500 hover:bg-cyan-400 text-slate-950 font-semibold text-xs transition-colors shadow-md shadow-cyan-500/20"
          >
            <Download className="h-3.5 w-3.5" />
            <span>Export CSV</span>
          </button>
        </div>
      </div>

      {/* Synchronized Multi-Robot Playback Viewer */}
      <div className="space-y-4">
        <div className="flex items-center justify-between">
          <h3 className="text-base font-bold text-foreground flex items-center gap-2">
            <Bot className="h-5 w-5 text-cyan-400" />
            Synchronized Multi-Algorithm Trajectory Playback
          </h3>

          {/* Synchronized Controls */}
          <div className="flex items-center gap-2">
            <button
              onClick={() => setActiveStep(0)}
              className="p-1.5 rounded-md border border-border bg-secondary hover:bg-muted text-muted-foreground"
              title="Reset"
            >
              <RotateCcw className="h-3.5 w-3.5" />
            </button>
            <button
              onClick={() => setIsPlaying(!isPlaying)}
              className={`flex items-center gap-1 px-3 py-1.5 rounded-md text-xs font-semibold ${
                isPlaying ? "bg-amber-500 text-slate-950" : "bg-cyan-500 text-slate-950"
              }`}
            >
              {isPlaying ? <Pause className="h-3.5 w-3.5" /> : <Play className="h-3.5 w-3.5" />}
              <span>{isPlaying ? "Pause" : "Play Replay"}</span>
            </button>
            <div className="flex items-center gap-0.5 bg-secondary p-0.5 rounded-md border border-border">
              {[1, 2, 4].map((spd) => (
                <button
                  key={spd}
                  onClick={() => setPlaybackSpeed(spd)}
                  className={`px-1.5 py-0.5 text-[10px] font-mono rounded ${
                    playbackSpeed === spd ? "bg-cyan-500 text-slate-950 font-bold" : "text-muted-foreground"
                  }`}
                >
                  {spd}×
                </button>
              ))}
            </div>
          </div>
        </div>

        {/* Playback Scrub Slider */}
        <div className="p-3 rounded-xl bg-card border border-border">
          <div className="flex justify-between text-xs text-muted-foreground font-mono mb-1">
            <span>Synchronized Step:</span>
            <span className="text-cyan-400 font-bold">
              {activeStep + 1} / {maxTrajectoryLen || 1}
            </span>
          </div>
          <input
            type="range"
            min="0"
            max={Math.max(0, maxTrajectoryLen - 1)}
            value={activeStep}
            onChange={(e) => setActiveStep(parseInt(e.target.value))}
            className="w-full accent-cyan-500 cursor-pointer"
          />
        </div>

        {/* Visual Mini Grids */}
        <div className={`grid ${gridLayoutClass} gap-4`}>
          {experiment.runs.map((run) => {
            const traj = runTrajectories[run.id] || runTrajectories[run.algorithm_identifier] || [];
            const currentFrame = traj[Math.min(activeStep, traj.length - 1)];
            const robotPos = currentFrame?.state || snapshot.start_position;
            const isSuccess = currentFrame?.done && !currentFrame?.collision;

            return (
              <div
                key={run.id}
                className="p-4 rounded-xl bg-card border border-border space-y-3 shadow-lg"
              >
                <div className="flex items-center justify-between">
                  <div>
                    <h4 className="text-sm font-bold text-foreground">
                      {getRunLabel(run)}
                    </h4>
                    <span className="text-[10px] text-muted-foreground font-mono">
                      Run #{run.id} • {run.planning_or_training_duration}s
                    </span>
                  </div>
                  <span
                    className={`text-[10px] font-mono px-2 py-0.5 rounded font-semibold ${
                      isSuccess
                        ? "bg-emerald-500/15 text-emerald-400 border border-emerald-500/20"
                        : "bg-cyan-500/15 text-cyan-400 border border-cyan-500/20"
                    }`}
                  >
                    {isSuccess ? "Goal Reached" : `Step ${Math.min(activeStep + 1, traj.length)}`}
                  </span>
                </div>

                {/* Grid */}
                <div className="flex justify-center bg-slate-950 p-2 rounded-lg border border-slate-800">
                  <div
                    className="grid gap-[1px] bg-slate-800 p-1 rounded"
                    style={{
                      gridTemplateRows: `repeat(${rows}, 28px)`,
                      gridTemplateColumns: `repeat(${columns}, 28px)`,
                    }}
                  >
                    {Array.from({ length: rows }).map((_, r) =>
                      Array.from({ length: columns }).map((_, c) => {
                        const cellKey = `${r},${c}`;
                        const isObstacle = obstacles.has(cellKey);
                        const isStart = snapshot.start_position[0] === r && snapshot.start_position[1] === c;
                        const isGoal = snapshot.goal_position[0] === r && snapshot.goal_position[1] === c;
                        const isRobot = robotPos[0] === r && robotPos[1] === c;

                        return (
                          <div
                            key={cellKey}
                            className={`w-7 h-7 flex items-center justify-center text-[9px] rounded font-mono ${
                              isObstacle
                                ? "bg-slate-900 border border-slate-950"
                                : isGoal
                                ? "bg-amber-500/30 border border-amber-400 font-bold text-amber-300"
                                : isStart
                                ? "bg-emerald-500/30 border border-emerald-400 font-bold text-emerald-300"
                                : isRobot
                                ? "bg-cyan-500 text-slate-950 font-bold ring-2 ring-white"
                                : "bg-slate-900/60 border border-slate-800"
                            }`}
                          >
                            {isRobot ? "🤖" : isGoal ? "🎯" : isStart ? "🚩" : ""}
                          </div>
                        );
                      })
                    )}
                  </div>
                </div>

                {/* Run metrics summary */}
                <div className="grid grid-cols-3 gap-2 text-center text-xs pt-1">
                  <div className="p-1.5 rounded bg-secondary/50 border border-border/50">
                    <span className="text-[10px] text-muted-foreground block">Success</span>
                    <span className="font-mono font-bold text-cyan-400">
                      {run.evaluation_result?.success_rate ?? 0}%
                    </span>
                  </div>
                  <div className="p-1.5 rounded bg-secondary/50 border border-border/50">
                    <span className="text-[10px] text-muted-foreground block">Avg Path</span>
                    <span className="font-mono font-bold text-foreground">
                      {run.evaluation_result?.average_path_length ?? 0}
                    </span>
                  </div>
                  <div className="p-1.5 rounded bg-secondary/50 border border-border/50">
                    <span className="text-[10px] text-muted-foreground block">Avg Reward</span>
                    <span className="font-mono font-bold text-emerald-400">
                      {run.evaluation_result?.average_cumulative_reward ?? 0}
                    </span>
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      </div>

      {/* Academic Insights Panel */}
      <div className="p-5 rounded-xl bg-gradient-to-r from-indigo-950/40 via-cyan-950/30 to-slate-900/40 border border-cyan-500/20 shadow-lg">
        <h3 className="text-sm font-bold text-foreground flex items-center gap-2 mb-3">
          <Sparkles className="h-4 w-4 text-cyan-400" />
          Quantitative Experimental Insights
        </h3>
        <ul className="space-y-2">
          {comparison.insights.map((insight, idx) => (
            <li
              key={idx}
              className="flex items-start gap-2.5 text-xs text-slate-300 leading-relaxed"
            >
              <CheckCircle2 className="h-4 w-4 text-cyan-400 shrink-0 mt-0.5" />
              <span>{insight}</span>
            </li>
          ))}
        </ul>
      </div>

      {/* Comparative Metrics Table */}
      <div className="p-5 rounded-xl bg-card border border-border space-y-4">
        <h3 className="text-sm font-bold text-foreground flex items-center gap-2">
          <Trophy className="h-4 w-4 text-amber-400" />
          Comprehensive Performance Metrics
        </h3>

        <div className="overflow-x-auto">
          <table className="w-full text-xs text-left border-collapse">
            <thead>
              <tr className="border-b border-border bg-secondary/60 text-muted-foreground font-mono">
                <th className="py-2.5 px-3">Algorithm</th>
                <th className="py-2.5 px-3">Category</th>
                <th className="py-2.5 px-3">Success Rate</th>
                <th className="py-2.5 px-3">Avg Path</th>
                <th className="py-2.5 px-3">Avg Reward</th>
                <th className="py-2.5 px-3">Collision Rate</th>
                <th className="py-2.5 px-3">Execution Time</th>
              </tr>
            </thead>
            <tbody>
              {comparison.metrics_table.map((row) => (
                <tr
                  key={row.run_id}
                  className="border-b border-border/50 hover:bg-muted/30 transition-colors font-mono"
                >
                  <td className="py-2.5 px-3 font-semibold text-foreground">
                    {row.algorithm_name}
                  </td>
                  <td className="py-2.5 px-3 text-muted-foreground font-sans">
                    {row.category}
                  </td>
                  <td className="py-2.5 px-3 text-cyan-400 font-bold">
                    {row.success_rate}%
                  </td>
                  <td className="py-2.5 px-3">{row.average_path_length}</td>
                  <td
                    className={`py-2.5 px-3 font-bold ${
                      row.average_cumulative_reward >= 0 ? "text-emerald-400" : "text-rose-400"
                    }`}
                  >
                    {row.average_cumulative_reward}
                  </td>
                  <td className="py-2.5 px-3 text-rose-400">
                    {Number(row.collision_rate).toFixed(2)}%
                  </td>
                  <td className="py-2.5 px-3 text-muted-foreground">
                    {row.execution_duration.toFixed(3)}s
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Comparison Charts */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Success Rate & Reward Bar Chart */}
        <div className="p-5 rounded-xl bg-card border border-border space-y-3">
          <h4 className="text-xs font-bold text-foreground uppercase font-mono tracking-wider">
            Success Rate &amp; Efficiency Comparison
          </h4>
          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={metricsBarData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
                <XAxis dataKey="name" stroke="#94a3b8" fontSize={11} />
                <YAxis stroke="#94a3b8" fontSize={11} />
                <Tooltip
                  contentStyle={{ backgroundColor: "#0f172a", borderColor: "#334155" }}
                />
                <Legend wrapperStyle={{ fontSize: "11px" }} />
                <Bar dataKey="Success Rate (%)" fill="#06b6d4" radius={[4, 4, 0, 0]} />
                <Bar dataKey="Avg Path Length" fill="#818cf8" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Learning Curves */}
        {learningCurveData.length > 0 && (
          <div className="p-5 rounded-xl bg-card border border-border space-y-3">
            <h4 className="text-xs font-bold text-foreground uppercase font-mono tracking-wider">
              Reinforcement Learning Curves (Cumulative Reward)
            </h4>
            <div className="h-64 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={learningCurveData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
                  <XAxis dataKey="episode" stroke="#94a3b8" fontSize={11} />
                  <YAxis stroke="#94a3b8" fontSize={11} />
                  <Tooltip
                    contentStyle={{ backgroundColor: "#0f172a", borderColor: "#334155" }}
                  />
                  <Legend wrapperStyle={{ fontSize: "11px" }} />
                  {Object.keys(comparison.training_curves).map((key, idx) => (
                    <Line
                      key={key}
                      type="monotone"
                      dataKey={key}
                      name={key}
                      stroke={CURVE_COLORS[idx % CURVE_COLORS.length]}
                      dot={false}
                      strokeWidth={2}
                    />
                  ))}
                </LineChart>
              </ResponsiveContainer>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};

