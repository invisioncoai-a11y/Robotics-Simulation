import React from "react";
import {
  Compass,
  Zap,
  ShieldAlert,
  CheckCircle2,
  Clock,
  Layers,
} from "lucide-react";
import { useSimulationPlaybackStore } from "../../stores/simulationPlaybackStore";
import { EvaluationResult } from "../../types";

interface SimulationStatsPanelProps {
  algorithmName?: string;
  category?: string;
  evaluationResult?: EvaluationResult;
}

const ACTION_LABELS: Record<number, string> = {
  0: "UP (↑)",
  1: "RIGHT (→)",
  2: "DOWN (↓)",
  3: "LEFT (←)",
};

export const SimulationStatsPanel: React.FC<SimulationStatsPanelProps> = ({
  algorithmName = "Algorithm Simulation",
  category = "Reinforcement Learning",
  evaluationResult,
}) => {
  const { currentStepIndex, trajectory } = useSimulationPlaybackStore();

  const currentStep = trajectory[currentStepIndex];

  // Cumulative metrics calculated up to current playback frame
  const { cumReward, collisionCount, isGoalReached } = React.useMemo(() => {
    if (!trajectory || trajectory.length === 0) {
      return { cumReward: 0, collisionCount: 0, isGoalReached: false };
    }
    let r = 0;
    let c = 0;
    for (let i = 0; i <= currentStepIndex && i < trajectory.length; i++) {
      r += trajectory[i].reward;
      if (trajectory[i].collision) c++;
    }
    const reached = currentStep ? currentStep.done && !currentStep.collision : false;
    return { cumReward: r, collisionCount: c, isGoalReached: reached };
  }, [trajectory, currentStepIndex, currentStep]);

  return (
    <div className="p-5 rounded-xl bg-card border border-border space-y-5">
      {/* Algorithm Header */}
      <div>
        <div className="flex items-center justify-between mb-1">
          <span className="text-xs uppercase font-mono tracking-wider text-muted-foreground">
            Active Trace
          </span>
          <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-cyan-500/10 text-cyan-400 border border-cyan-500/20 font-semibold">
            {category}
          </span>
        </div>
        <h3 className="text-base font-bold text-foreground">{algorithmName}</h3>
      </div>

      {/* Real-time frame statistics */}
      <div className="grid grid-cols-2 gap-3 text-xs">
        <div className="p-3 rounded-lg bg-secondary/50 border border-border/60">
          <div className="flex items-center gap-1.5 text-muted-foreground mb-1">
            <Compass className="h-3.5 w-3.5 text-cyan-400" />
            <span>Position</span>
          </div>
          <span className="text-sm font-mono font-bold text-foreground">
            {currentStep ? `[${currentStep.state[0]}, ${currentStep.state[1]}]` : "—"}
          </span>
        </div>

        <div className="p-3 rounded-lg bg-secondary/50 border border-border/60">
          <div className="flex items-center gap-1.5 text-muted-foreground mb-1">
            <Zap className="h-3.5 w-3.5 text-amber-400" />
            <span>Action</span>
          </div>
          <span className="text-sm font-mono font-bold text-foreground">
            {currentStep ? ACTION_LABELS[currentStep.action] || currentStep.action : "—"}
          </span>
        </div>

        <div className="p-3 rounded-lg bg-secondary/50 border border-border/60">
          <div className="flex items-center gap-1.5 text-muted-foreground mb-1">
            <Clock className="h-3.5 w-3.5 text-indigo-400" />
            <span>Cumulative Reward</span>
          </div>
          <span
            className={`text-sm font-mono font-bold ${
              cumReward >= 0 ? "text-emerald-400" : "text-rose-400"
            }`}
          >
            {cumReward.toFixed(1)}
          </span>
        </div>

        <div className="p-3 rounded-lg bg-secondary/50 border border-border/60">
          <div className="flex items-center gap-1.5 text-muted-foreground mb-1">
            <ShieldAlert className="h-3.5 w-3.5 text-rose-400" />
            <span>Collisions</span>
          </div>
          <span className="text-sm font-mono font-bold text-foreground">
            {collisionCount}
          </span>
        </div>
      </div>

      {/* State Status Banner */}
      <div
        className={`p-3 rounded-lg border flex items-center gap-2.5 text-xs ${
          isGoalReached
            ? "bg-emerald-500/10 border-emerald-500/30 text-emerald-300 font-semibold"
            : currentStep?.collision
            ? "bg-rose-500/10 border-rose-500/30 text-rose-300"
            : "bg-secondary/40 border-border text-muted-foreground"
        }`}
      >
        {isGoalReached ? (
          <>
            <CheckCircle2 className="h-4 w-4 text-emerald-400 shrink-0" />
            <span>Goal State Reached! Episode Completed Successfully.</span>
          </>
        ) : currentStep?.collision ? (
          <>
            <ShieldAlert className="h-4 w-4 text-rose-400 shrink-0" />
            <span>Collision Occurred: Robot bounced back to current state.</span>
          </>
        ) : (
          <>
            <Layers className="h-4 w-4 text-cyan-400 shrink-0" />
            <span>Navigating grid-world according to computed policy...</span>
          </>
        )}
      </div>

      {/* Evaluated Aggregate Metrics */}
      {evaluationResult && (
        <div className="pt-3 border-t border-border/60 space-y-2">
          <span className="text-xs uppercase font-mono tracking-wider text-muted-foreground block">
            Overall Evaluation ({evaluationResult.evaluation_episodes} Episodes)
          </span>

          <div className="grid grid-cols-3 gap-2 text-center text-xs">
            <div className="p-2 rounded bg-secondary/40 border border-border/50">
              <span className="text-[10px] text-muted-foreground block">Success</span>
              <span className="font-mono font-bold text-cyan-400">
                {evaluationResult.success_rate}%
              </span>
            </div>
            <div className="p-2 rounded bg-secondary/40 border border-border/50">
              <span className="text-[10px] text-muted-foreground block">Avg Path</span>
              <span className="font-mono font-bold text-foreground">
                {evaluationResult.average_path_length}
              </span>
            </div>
            <div className="p-2 rounded bg-secondary/40 border border-border/50">
              <span className="text-[10px] text-muted-foreground block">Collision Rate</span>
              <span className="font-mono font-bold text-rose-400">
                {Number(evaluationResult.collision_rate).toFixed(2)}%
              </span>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

