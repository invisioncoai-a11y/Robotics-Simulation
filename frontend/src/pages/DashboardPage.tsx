import React from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  Compass,
  Grid,
  PlaySquare,
  BarChart3,
  BookOpen,
  ArrowRight,
  Sparkles,
  Bot,
  BrainCircuit,
  Plus,
} from "lucide-react";
import { api } from "../services/api";
import { Maze, ExperimentStats, AlgorithmMetadata } from "../types";

export const DashboardPage: React.FC = () => {
  const navigate = useNavigate();
  const [mazes, setMazes] = React.useState<Maze[]>([]);
  const [experimentStats, setExperimentStats] = React.useState<ExperimentStats | null>(null);
  const [algorithms, setAlgorithms] = React.useState<AlgorithmMetadata[]>([]);
  const [loading, setLoading] = React.useState(true);

  React.useEffect(() => {
    let mounted = true;
    Promise.all([
      api.getMazes().catch(() => []),
      api.getExperimentStats().catch(() => null),
      api.getAlgorithms().catch(() => ({ algorithms: [] })),
    ]).then(([mList, expStats, algoRes]) => {
      if (mounted) {
        setMazes(mList);
        setExperimentStats(expStats);
        setAlgorithms(algoRes.algorithms);
        setLoading(false);
      }
    });
    return () => {
      mounted = false;
    };
  }, []);

  return (
    <div className="space-y-10">
      {/* Hero Section */}
      <div className="relative overflow-hidden rounded-2xl bg-gradient-to-r from-slate-900 via-indigo-950/60 to-cyan-950/40 border border-cyan-500/20 p-8 shadow-2xl">
        <div className="relative z-10 max-w-3xl space-y-4">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-cyan-500/10 text-cyan-400 border border-cyan-500/20 text-xs font-mono font-medium">
            <Sparkles className="h-3.5 w-3.5" />
            AI630 Robotics and Planning
          </div>

          <h1 className="text-3xl sm:text-4xl font-extrabold tracking-tight text-white">
            Intelligent Autonomous Robot Navigation Platform
          </h1>

          <p className="text-sm sm:text-base text-slate-300 leading-relaxed">
            Design complex environments, simulate stochastic grid worlds, and benchmark
            dynamic programming planning against model-free reinforcement learning.
          </p>

          <div className="flex flex-wrap items-center gap-3 pt-2">
            <Link
              to="/mazes/new"
              className="flex items-center gap-2 px-5 py-2.5 rounded-lg bg-cyan-500 hover:bg-cyan-400 text-slate-950 font-bold text-sm shadow-lg shadow-cyan-500/25 transition-all hover:scale-105"
            >
              <Plus className="h-4 w-4 stroke-[3]" />
              <span>Design New Maze</span>
            </Link>

            <Link
              to="/simulation"
              className="flex items-center gap-2 px-5 py-2.5 rounded-lg bg-secondary hover:bg-muted text-foreground border border-border font-medium text-sm transition-colors"
            >
              <PlaySquare className="h-4 w-4 text-cyan-400" />
              <span>Launch Simulation</span>
            </Link>
          </div>
        </div>

        {/* Decorative Grid Illustration */}
        <div className="absolute right-0 top-0 bottom-0 w-1/3 opacity-15 pointer-events-none hidden lg:flex items-center justify-center">
          <BrainCircuit className="h-80 w-80 text-cyan-400" />
        </div>
      </div>

      {/* Real Statistics Metric Counters */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <div className="p-5 rounded-xl bg-card border border-border shadow-sm flex items-center justify-between">
          <div>
            <span className="text-xs uppercase font-mono text-muted-foreground block mb-1">
              Saved Mazes in MySQL
            </span>
            <span className="text-2xl font-extrabold text-foreground font-mono">
              {loading ? "..." : mazes.length}
            </span>
          </div>
          <div className="p-3 rounded-lg bg-cyan-500/10 text-cyan-400 border border-cyan-500/20">
            <Grid className="h-6 w-6" />
          </div>
        </div>

        <div className="p-5 rounded-xl bg-card border border-border shadow-sm flex items-center justify-between">
          <div>
            <span className="text-xs uppercase font-mono text-muted-foreground block mb-1">
              Completed Experiments
            </span>
            <span className="text-2xl font-extrabold text-foreground font-mono">
              {loading ? "..." : experimentStats?.completed ?? 0}
            </span>
            {!loading && experimentStats && experimentStats.total !== experimentStats.completed && (
              <span className="text-[11px] text-muted-foreground font-mono block">
                {experimentStats.total} total logged
              </span>
            )}
          </div>
          <div className="p-3 rounded-lg bg-indigo-500/10 text-indigo-400 border border-indigo-500/20">
            <BarChart3 className="h-6 w-6" />
          </div>
        </div>

        <div className="p-5 rounded-xl bg-card border border-border shadow-sm flex items-center justify-between">
          <div>
            <span className="text-xs uppercase font-mono text-muted-foreground block mb-1">
              Core Algorithms
            </span>
            <span className="text-2xl font-extrabold text-cyan-400 font-mono">
              {loading ? "..." : algorithms.length}
            </span>
          </div>
          <div className="p-3 rounded-lg bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
            <Bot className="h-6 w-6" />
          </div>
        </div>
      </div>

      {/* Planning vs Learning Architectural Overview */}
      <div className="p-6 rounded-xl bg-card border border-border space-y-4">
        <div className="flex items-center justify-between">
          <div>
            <h2 className="text-lg font-bold text-foreground">
              Planning vs. Reinforcement Learning
            </h2>
            <p className="text-xs text-muted-foreground mt-0.5">
              The fundamental duality in autonomous decision-making systems
            </p>
          </div>
          <Link
            to="/learn"
            className="flex items-center gap-1.5 text-xs text-cyan-400 hover:underline font-medium"
          >
            <span>Read Theory</span>
            <ArrowRight className="h-3.5 w-3.5" />
          </Link>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
          <div className="p-4 rounded-lg bg-secondary/40 border border-indigo-500/20 space-y-2">
            <div className="flex items-center gap-2">
              <span className="h-2 w-2 rounded-full bg-indigo-400" />
              <h3 className="font-bold text-sm text-foreground">
                Model-Based Planning (Dynamic Programming)
              </h3>
            </div>
            <p className="text-muted-foreground leading-relaxed">
              Algorithms such as <strong>Value Iteration</strong> and{" "}
              <strong>Policy Iteration</strong> assume complete knowledge of the transition
              probability matrix <code className="text-indigo-300">P(s' | s, a)</code> and reward function{" "}
              <code className="text-indigo-300">R(s, a, s')</code>. They globally converge to the optimal policy
              without trial-and-error environment interaction.
            </p>
          </div>

          <div className="p-4 rounded-lg bg-secondary/40 border border-cyan-500/20 space-y-2">
            <div className="flex items-center gap-2">
              <span className="h-2 w-2 rounded-full bg-cyan-400" />
              <h3 className="font-bold text-sm text-foreground">
                Model-Free Learning (Temporal Difference)
              </h3>
            </div>
            <p className="text-muted-foreground leading-relaxed">
              Algorithms like <strong>Q-Learning (off-policy)</strong> and{" "}
              <strong>SARSA (on-policy)</strong> interact directly with the simulated environment
              through trial-and-error actions. They observe state transitions and rewards,
              learning state-action values <code className="text-cyan-300">Q(s, a)</code> while managing the
              exploration-exploitation trade-off.
            </p>
          </div>
        </div>
      </div>

      {/* Preset Mazes Quick-Launcher */}
      <div className="space-y-4">
        <div className="flex items-center justify-between">
          <h2 className="text-lg font-bold text-foreground">
            Featured Academic Mazes
          </h2>
          <Link
            to="/mazes"
            className="flex items-center gap-1.5 text-xs text-cyan-400 hover:underline font-medium"
          >
            <span>View All Mazes</span>
            <ArrowRight className="h-3.5 w-3.5" />
          </Link>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          {mazes.slice(0, 3).map((maze) => (
            <div
              key={maze.id}
              className="p-5 rounded-xl bg-card border border-border hover:border-cyan-500/40 transition-all space-y-3 shadow-md flex flex-col justify-between"
            >
              <div>
                <div className="flex items-center justify-between mb-1">
                  <h3 className="text-sm font-bold text-foreground">{maze.name}</h3>
                  <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-secondary text-muted-foreground">
                    {maze.rows}×{maze.columns}
                  </span>
                </div>
                <p className="text-xs text-muted-foreground line-clamp-2">
                  {maze.description || "Simulated grid-world benchmark environment."}
                </p>
              </div>

              <div className="pt-2 border-t border-border/50 flex items-center justify-between text-xs">
                <span className="text-muted-foreground font-mono">
                  {maze.obstacles.length} obstacles
                </span>
                <Link
                  to={`/simulation?maze_id=${maze.id}`}
                  className="flex items-center gap-1 text-cyan-400 hover:underline font-medium"
                >
                  <PlaySquare className="h-3.5 w-3.5" />
                  <span>Simulate</span>
                </Link>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};
