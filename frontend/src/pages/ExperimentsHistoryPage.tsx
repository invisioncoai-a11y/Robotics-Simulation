import React from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  BarChart3,
  Sparkles,
  Play,
  Download,
  CheckCircle2,
  Clock,
  AlertTriangle,
  RefreshCw,
  FlaskConical,
} from "lucide-react";
import { api } from "../services/api";
import { Experiment } from "../types";

export const ExperimentsHistoryPage: React.FC = () => {
  const navigate = useNavigate();
  const [experiments, setExperiments] = React.useState<Experiment[]>([]);
  const [totalExperiments, setTotalExperiments] = React.useState<number>(0);
  const [page, setPage] = React.useState<number>(0);
  const [statusFilter, setStatusFilter] = React.useState<string>("all");
  const pageSize = 15;
  const [loading, setLoading] = React.useState(true);
  const [launchingPreset, setLaunchingPreset] = React.useState<string | null>(null);

  const fetchExperiments = React.useCallback(() => {
    setLoading(true);
    api
      .getExperimentsPaginated({
        skip: page * pageSize,
        limit: pageSize,
        status: statusFilter,
      })
      .then(({ items, total }) => {
        setExperiments(items);
        setTotalExperiments(total);
        setLoading(false);
      })
      .catch((err: any) => {
        console.error("Failed to fetch experiments:", err);
        setLoading(false);
      });
  }, [page, statusFilter]);

  React.useEffect(() => {
    fetchExperiments();
  }, [fetchExperiments]);

  // One-click Academic Experiment Presets A, B, C, D
  const handleLaunchPreset = async (presetKey: "expA" | "expB" | "expC" | "expD") => {
    setLaunchingPreset(presetKey);
    try {
      let payload: any;
      if (presetKey === "expA") {
        // Experiment A: Planning vs Learning
        payload = {
          name: "Experiment A — Planning vs Learning Benchmark",
          maze_definition: {
            name: "AI630 Benchmark Grid (8x8)",
            rows: 8,
            columns: 8,
            start_position: [0, 0],
            goal_position: [7, 7],
            obstacles: [
              [1, 2], [2, 2], [3, 2],
              [4, 5], [5, 5], [6, 5],
              [2, 4], [3, 4],
            ],
            movement_dynamics: {
              intended_prob: 0.8,
              slip_left_prob: 0.1,
              slip_right_prob: 0.1,
            },
            rewards: {
              step_reward: -1.0,
              goal_reward: 100.0,
              collision_penalty: -10.0,
            },
          },
          algorithms: [
            { algorithm_id: "value_iteration", parameters: { gamma: 0.95, theta: 1e-4 } },
            { algorithm_id: "policy_iteration", parameters: { gamma: 0.95, theta_eval: 1e-4 } },
            { algorithm_id: "q_learning", parameters: { alpha: 0.1, gamma: 0.95, epsilon: 0.3, episodes: 400 } },
            { algorithm_id: "sarsa", parameters: { alpha: 0.1, gamma: 0.95, epsilon: 0.3, episodes: 400 } },
          ],
          random_seeds: [42, 123, 999],
          evaluation_episodes: 50,
        };
      } else if (presetKey === "expB") {
        // Experiment B: Exploration Strategies (epsilon 0.9, 0.3, 0.05)
        payload = {
          name: "Experiment B — Epsilon Exploration Sensitivity",
          maze_definition: {
            name: "AI630 Standard Maze (8x8)",
            rows: 8,
            columns: 8,
            start_position: [0, 0],
            goal_position: [7, 7],
            obstacles: [[1, 2], [2, 2], [3, 2], [4, 5], [5, 5]],
            movement_dynamics: { intended_prob: 0.8, slip_left_prob: 0.1, slip_right_prob: 0.1 },
            rewards: { step_reward: -1.0, goal_reward: 100.0, collision_penalty: -10.0 },
          },
          algorithms: [
            { algorithm_id: "q_learning", parameters: { alpha: 0.1, gamma: 0.95, epsilon: 0.9, is_decaying: false, episodes: 350 } },
            { algorithm_id: "q_learning", parameters: { alpha: 0.1, gamma: 0.95, epsilon: 0.3, is_decaying: false, episodes: 350 } },
            { algorithm_id: "q_learning", parameters: { alpha: 0.1, gamma: 0.95, epsilon: 0.05, is_decaying: false, episodes: 350 } },
            { algorithm_id: "q_learning", parameters: { alpha: 0.1, gamma: 0.95, epsilon: 1.0, is_decaying: true, epsilon_decay: 0.99, episodes: 350 } },
          ],
          random_seeds: [42, 123, 999],
          evaluation_episodes: 50,
        };
      } else if (presetKey === "expC") {
        // Experiment C: Environment Complexity (Simple Corridor vs. Complex Serpentine)
        // 1. Submit Simple Corridor benchmark
        const payloadSimple: any = {
          name: "Experiment C1 — Simple Corridor Environment (8x8, 4 Obstacles)",
          maze_definition: {
            name: "Simple Corridor (8x8)",
            rows: 8,
            columns: 8,
            start_position: [0, 0],
            goal_position: [7, 7],
            obstacles: [[2, 2], [2, 3], [5, 4], [5, 5]],
            movement_dynamics: { intended_prob: 0.8, slip_left_prob: 0.1, slip_right_prob: 0.1 },
            rewards: { step_reward: -1.0, goal_reward: 100.0, collision_penalty: -10.0 },
          },
          algorithms: [
            { algorithm_id: "value_iteration", parameters: { gamma: 0.95 } },
            { algorithm_id: "policy_iteration", parameters: { gamma: 0.95 } },
            { algorithm_id: "q_learning", parameters: { episodes: 350, alpha: 0.15 } },
            { algorithm_id: "sarsa", parameters: { episodes: 350, alpha: 0.15 } },
          ],
          random_seeds: [42, 123, 999],
          evaluation_episodes: 50,
        };
        const c1Created = await api.createExperiment(payloadSimple);

        // 2. Submit Complex Serpentine benchmark
        payload = {
          name: "Experiment C2 — Complex Serpentine Environment (8x8, 18 Obstacles)",
          maze_definition: {
            name: "Complex Serpentine Grid (8x8)",
            rows: 8,
            columns: 8,
            start_position: [0, 0],
            goal_position: [7, 7],
            obstacles: [
              [1, 0], [1, 1], [1, 2], [1, 3], [1, 4], [1, 5],
              [3, 2], [3, 3], [3, 4], [3, 5], [3, 6], [3, 7],
              [5, 0], [5, 1], [5, 2], [5, 3], [5, 4], [5, 5],
            ],
            movement_dynamics: {
              intended_prob: 0.8,
              slip_left_prob: 0.1,
              slip_right_prob: 0.1,
            },
            rewards: { step_reward: -1.0, goal_reward: 100.0, collision_penalty: -10.0 },
          },
          algorithms: [
            { algorithm_id: "value_iteration", parameters: { gamma: 0.95 } },
            { algorithm_id: "policy_iteration", parameters: { gamma: 0.95 } },
            { algorithm_id: "q_learning", parameters: { episodes: 350, alpha: 0.15 } },
            { algorithm_id: "sarsa", parameters: { episodes: 350, alpha: 0.15 } },
          ],
          random_seeds: [42, 123, 999],
          evaluation_episodes: 50,
        };
        const c2Created = await api.createExperiment(payload);
        navigate(`/compare/${c2Created.id}?paired_id=${c1Created.id}`);
        return;
      } else {
        // Experiment D: Dyna-Q Sample Efficiency vs Q-Learning
        payload = {
          name: "Experiment D — Dyna-Q vs Q-Learning Sample Efficiency",
          maze_definition: {
            name: "AI630 Benchmark Grid (8x8)",
            rows: 8,
            columns: 8,
            start_position: [0, 0],
            goal_position: [7, 7],
            obstacles: [
              [1, 2], [2, 2], [3, 2],
              [4, 5], [5, 5], [6, 5],
              [2, 4], [3, 4],
            ],
            movement_dynamics: { intended_prob: 0.8, slip_left_prob: 0.1, slip_right_prob: 0.1 },
            rewards: { step_reward: -1.0, goal_reward: 100.0, collision_penalty: -10.0 },
          },
          algorithms: [
            { algorithm_id: "q_learning", parameters: { episodes: 250, alpha: 0.15, epsilon: 0.4 } },
            { algorithm_id: "dyna_q", parameters: { episodes: 250, alpha: 0.15, epsilon: 0.4, planning_steps: 5 } },
            { algorithm_id: "dyna_q", parameters: { episodes: 250, alpha: 0.15, epsilon: 0.4, planning_steps: 10 } },
            { algorithm_id: "monte_carlo", parameters: { episodes: 250, alpha: 0.08, epsilon: 0.4 } },
          ],
          random_seeds: [42, 123, 999],
          evaluation_episodes: 50,
        };
      }

      const created = await api.createExperiment(payload);
      navigate(`/compare/${created.id}`);
    } catch (err: any) {
      alert(`Preset launch failed: ${err.message}`);
    } finally {
      setLaunchingPreset(null);
    }
  };

  return (
    <div className="space-y-8">
      {/* Header */}
      <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 p-5 rounded-xl bg-card border border-border">
        <div>
          <h1 className="text-xl font-bold text-foreground">Experiments History &amp; Benchmarks</h1>
          <p className="text-xs text-muted-foreground mt-0.5">
            Archived quantitative evaluations persisted in MySQL with reproducible random seeds.
          </p>
        </div>

        <button
          onClick={fetchExperiments}
          className="flex items-center gap-2 px-3 py-1.5 rounded-lg border border-border bg-secondary hover:bg-muted text-muted-foreground hover:text-foreground text-xs font-medium transition-colors"
        >
          <RefreshCw className="h-3.5 w-3.5" />
          <span>Refresh Records</span>
        </button>
      </div>

      {/* Mandatory University Experiments Presets Bar */}
      <div className="p-5 rounded-xl bg-gradient-to-r from-slate-900 via-indigo-950/40 to-cyan-950/30 border border-cyan-500/20 space-y-4">
        <div className="flex items-center gap-2">
          <FlaskConical className="h-5 w-5 text-cyan-400" />
          <div>
            <h2 className="text-sm font-bold text-foreground">
              Course AI630 Mandatory Academic Experiments
            </h2>
            <p className="text-xs text-muted-foreground">
              Launch predefined experimental configurations with one click.
            </p>
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4 pt-1">
          {/* Preset A */}
          <div className="p-4 rounded-lg bg-card/60 border border-border flex flex-col justify-between space-y-3">
            <div>
              <div className="flex items-center justify-between mb-1">
                <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-cyan-500/10 text-cyan-400 font-bold border border-cyan-500/20">
                  Experiment A
                </span>
                <span className="text-[10px] text-muted-foreground font-mono">4 Algorithms</span>
              </div>
              <h3 className="text-xs font-bold text-foreground">Planning vs. Learning</h3>
              <p className="text-[11px] text-muted-foreground mt-1">
                Compares VI, PI, Q-Learning, and SARSA on identical 8×8 grid with 0.8 stochastic slip.
              </p>
            </div>
            <button
              onClick={() => handleLaunchPreset("expA")}
              disabled={!!launchingPreset}
              className="w-full flex items-center justify-center gap-1.5 px-3 py-2 rounded-md bg-cyan-500 hover:bg-cyan-400 text-slate-950 font-bold text-xs shadow-md shadow-cyan-500/20 transition-all disabled:opacity-40"
            >
              <Play className="h-3.5 w-3.5 fill-current" />
              <span>{launchingPreset === "expA" ? "Running..." : "Run Experiment A"}</span>
            </button>
          </div>

          {/* Preset B */}
          <div className="p-4 rounded-lg bg-card/60 border border-border flex flex-col justify-between space-y-3">
            <div>
              <div className="flex items-center justify-between mb-1">
                <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-indigo-500/10 text-indigo-400 font-bold border border-indigo-500/20">
                  Experiment B
                </span>
                <span className="text-[10px] text-muted-foreground font-mono">ε-Greedy</span>
              </div>
              <h3 className="text-xs font-bold text-foreground">Exploration Analysis</h3>
              <p className="text-[11px] text-muted-foreground mt-1">
                Compares ε=0.9, ε=0.3, ε=0.05, and decaying schedule to inspect exploration failure.
              </p>
            </div>
            <button
              onClick={() => handleLaunchPreset("expB")}
              disabled={!!launchingPreset}
              className="w-full flex items-center justify-center gap-1.5 px-3 py-2 rounded-md bg-indigo-500 hover:bg-indigo-400 text-white font-bold text-xs shadow-md shadow-indigo-500/20 transition-all disabled:opacity-40"
            >
              <Play className="h-3.5 w-3.5 fill-current" />
              <span>{launchingPreset === "expB" ? "Running..." : "Run Experiment B"}</span>
            </button>
          </div>

          {/* Preset C */}
          <div className="p-4 rounded-lg bg-card/60 border border-border flex flex-col justify-between space-y-3">
            <div>
              <div className="flex items-center justify-between mb-1">
                <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-amber-500/10 text-amber-400 font-bold border border-amber-500/20">
                  Experiment C
                </span>
                <span className="text-[10px] text-muted-foreground font-mono">Simple vs Complex</span>
              </div>
              <h3 className="text-xs font-bold text-foreground">Environment Complexity</h3>
              <p className="text-[11px] text-muted-foreground mt-1">
                Compares a simple corridor maze against a complex serpentine maze with additional obstacles and stochastic movement.
              </p>
            </div>
            <button
              onClick={() => handleLaunchPreset("expC")}
              disabled={!!launchingPreset}
              className="w-full flex items-center justify-center gap-1.5 px-3 py-2 rounded-md bg-amber-500 hover:bg-amber-400 text-slate-950 font-bold text-xs shadow-md shadow-amber-500/20 transition-all disabled:opacity-40"
            >
              <Play className="h-3.5 w-3.5 fill-current" />
              <span>{launchingPreset === "expC" ? "Running..." : "Run Experiment C"}</span>
            </button>
          </div>

          {/* Preset D: Dyna-Q Sample Efficiency */}
          <div className="p-4 rounded-lg bg-card/60 border border-border flex flex-col justify-between space-y-3">
            <div>
              <div className="flex items-center justify-between mb-1">
                <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-purple-500/10 text-purple-400 font-bold border border-purple-500/20">
                  Experiment D (Ext)
                </span>
                <span className="text-[10px] text-muted-foreground font-mono">Dyna-Q vs Q-Learning</span>
              </div>
              <h3 className="text-xs font-bold text-foreground">Dyna-Q Sample Efficiency</h3>
              <p className="text-[11px] text-muted-foreground mt-1">
                Evaluates Dyna-Q (k=5, 10 planning steps) learning speed and cumulative reward against standard Q-Learning.
              </p>
            </div>
            <button
              onClick={() => handleLaunchPreset("expD")}
              disabled={!!launchingPreset}
              className="w-full flex items-center justify-center gap-1.5 px-3 py-2 rounded-md bg-purple-500 hover:bg-purple-400 text-white font-bold text-xs shadow-md shadow-purple-500/20 transition-all disabled:opacity-40"
            >
              <Play className="h-3.5 w-3.5 fill-current" />
              <span>{launchingPreset === "expD" ? "Running..." : "Run Experiment D"}</span>
            </button>
          </div>
        </div>
      </div>

      {/* Experiments History Table */}
      <div className="p-5 rounded-xl bg-card border border-border space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <h2 className="text-sm font-bold text-foreground">
            Persisted Experiment Registry ({totalExperiments})
          </h2>

          <div className="flex items-center gap-2">
            <select
              aria-label="Filter experiments by status"
              value={statusFilter}
              onChange={(e) => {
                setStatusFilter(e.target.value);
                setPage(0);
              }}
              className="px-2.5 py-1.5 rounded-lg bg-secondary border border-border text-xs font-medium text-foreground"
            >
              <option value="all">All Statuses</option>
              <option value="completed">Completed</option>
              <option value="running">Running</option>
              <option value="queued">Queued</option>
              <option value="failed">Failed</option>
              <option value="cancelled">Cancelled</option>
            </select>
          </div>
        </div>

        {loading ? (
          <div className="text-center py-12 text-muted-foreground text-xs font-mono">
            Loading experiments from MySQL...
          </div>
        ) : experiments.length === 0 ? (
          <div className="text-center py-12 text-muted-foreground text-xs font-mono">
            No experiments logged yet. Launch one of the presets above or run a custom simulation!
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-xs text-left border-collapse">
              <thead>
                <tr className="border-b border-border bg-secondary/60 text-muted-foreground font-mono">
                  <th className="py-2.5 px-3">ID</th>
                  <th className="py-2.5 px-3">Experiment Name</th>
                  <th className="py-2.5 px-3">Status</th>
                  <th className="py-2.5 px-3">Runs</th>
                  <th className="py-2.5 px-3">Created At</th>
                  <th className="py-2.5 px-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody>
                {experiments.map((exp) => (
                  <tr
                    key={exp.id}
                    className="border-b border-border/50 hover:bg-muted/30 transition-colors font-mono"
                  >
                    <td className="py-3 px-3 text-muted-foreground">#{exp.id}</td>
                    <td className="py-3 px-3 font-semibold text-foreground font-sans">
                      <Link
                        to={`/compare/${exp.id}`}
                        className="hover:text-cyan-400 hover:underline"
                      >
                        {exp.name}
                      </Link>
                    </td>
                    <td className="py-3 px-3">
                      <span
                        className={`inline-flex items-center gap-1 px-2 py-0.5 rounded text-[11px] font-semibold ${
                          exp.status === "completed"
                            ? "bg-emerald-500/10 text-emerald-400 border border-emerald-500/20"
                            : exp.status === "running"
                            ? "bg-cyan-500/10 text-cyan-400 border border-cyan-500/20 animate-pulse"
                            : exp.status === "failed"
                            ? "bg-rose-500/10 text-rose-400 border border-rose-500/20"
                            : "bg-secondary text-muted-foreground"
                        }`}
                      >
                        {exp.status === "completed" && <CheckCircle2 className="h-3 w-3" />}
                        {exp.status === "running" && <RefreshCw className="h-3 w-3 animate-spin" />}
                        {exp.status}
                      </span>
                    </td>
                    <td className="py-3 px-3 text-muted-foreground">
                      {exp.runs.length} algorithms
                    </td>
                    <td className="py-3 px-3 text-muted-foreground font-sans text-[11px]">
                      {new Date(exp.created_at).toLocaleString()}
                    </td>
                    <td className="py-3 px-3 text-right">
                      <div className="flex items-center justify-end gap-1.5">
                        <Link
                          to={`/compare/${exp.id}`}
                          className="px-2.5 py-1 rounded bg-cyan-500/10 hover:bg-cyan-500/20 text-cyan-400 text-xs font-medium transition-colors"
                        >
                          View Comparison
                        </Link>
                        <a
                          href={api.getExportUrl(exp.id, "csv")}
                          target="_blank"
                          rel="noreferrer"
                          className="p-1 rounded border border-border bg-secondary hover:bg-muted text-muted-foreground hover:text-foreground transition-colors"
                          title="Export CSV"
                        >
                          <Download className="h-3.5 w-3.5" />
                        </a>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {/* Pagination Bar */}
        {totalExperiments > pageSize && (
          <div className="flex items-center justify-between pt-3 border-t border-border/50 text-xs font-mono">
            <span className="text-muted-foreground">
              Showing {page * pageSize + 1}–{Math.min((page + 1) * pageSize, totalExperiments)} of {totalExperiments}
            </span>
            <div className="flex items-center gap-2">
              <button
                onClick={() => setPage((p) => Math.max(0, p - 1))}
                disabled={page === 0}
                className="px-3 py-1 rounded border border-border bg-secondary hover:bg-muted text-foreground disabled:opacity-40"
              >
                Previous
              </button>
              <span className="text-muted-foreground">
                Page {page + 1} / {Math.ceil(totalExperiments / pageSize)}
              </span>
              <button
                onClick={() =>
                  setPage((p) =>
                    (p + 1) * pageSize < totalExperiments ? p + 1 : p
                  )
                }
                disabled={(page + 1) * pageSize >= totalExperiments}
                className="px-3 py-1 rounded border border-border bg-secondary hover:bg-muted text-foreground disabled:opacity-40"
              >
                Next
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};
