import React from "react";
import {
  Play,
  Pause,
  RotateCcw,
  SkipBack,
  SkipForward,
  Eye,
  Navigation,
  Activity,
  Footprints,
} from "lucide-react";
import { useSimulationPlaybackStore } from "../../stores/simulationPlaybackStore";

export const PlaybackControls: React.FC = () => {
  const {
    currentStepIndex,
    isPlaying,
    playbackSpeed,
    showPath,
    showPolicy,
    showValues,
    showVisited,
    trajectory,
    togglePlay,
    setPlaybackSpeed,
    stepForward,
    stepBackward,
    restart,
    setCurrentStepIndex,
    toggleShowPath,
    toggleShowPolicy,
    toggleShowValues,
    toggleShowVisited,
  } = useSimulationPlaybackStore();

  const totalSteps = trajectory.length > 0 ? trajectory.length - 1 : 0;
  const disabledHint = trajectory.length === 0 ? "Execute an algorithm simulation above to enable playback" : undefined;

  // Auto-play loop using playback speed
  React.useEffect(() => {
    if (!isPlaying) return;

    const intervalMs = Math.round(500 / playbackSpeed);
    const timer = setInterval(() => {
      if (currentStepIndex < totalSteps) {
        stepForward();
      } else {
        togglePlay(); // stop at end
      }
    }, intervalMs);

    return () => clearInterval(timer);
  }, [isPlaying, currentStepIndex, totalSteps, playbackSpeed, stepForward, togglePlay]);

  return (
    <div className="p-4 rounded-xl bg-card border border-border space-y-4">
      {/* Timeline Slider */}
      <div className="space-y-1.5">
        <div className="flex items-center justify-between text-xs text-muted-foreground font-mono">
          <span>Simulation Step:</span>
          <span className="text-cyan-400 font-semibold">
            {trajectory.length > 0 ? currentStepIndex + 1 : 0} / {trajectory.length}
          </span>
        </div>
        <input
          type="range"
          min="0"
          max={totalSteps}
          value={currentStepIndex}
          onChange={(e) => setCurrentStepIndex(parseInt(e.target.value))}
          disabled={trajectory.length <= 1}
          className="w-full accent-cyan-500 cursor-pointer disabled:opacity-40"
        />
      </div>

      {/* Main Transport Controls */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        {/* Playback Buttons */}
        <div className="flex items-center gap-1.5">
          <button
            onClick={restart}
            disabled={trajectory.length === 0}
            className="p-2 rounded-lg border border-border bg-secondary hover:bg-muted text-muted-foreground hover:text-foreground disabled:opacity-40 transition-colors"
            title={disabledHint || "Restart to Beginning"}
          >
            <RotateCcw className="h-4 w-4" />
          </button>
          <button
            onClick={stepBackward}
            disabled={currentStepIndex === 0 || trajectory.length === 0}
            className="p-2 rounded-lg border border-border bg-secondary hover:bg-muted text-muted-foreground hover:text-foreground disabled:opacity-40 transition-colors"
            title={disabledHint || "Step Backward"}
          >
            <SkipBack className="h-4 w-4" />
          </button>
          <button
            onClick={togglePlay}
            disabled={trajectory.length === 0}
            title={disabledHint || (isPlaying ? "Pause Playback" : "Play Simulation")}
            className={`flex items-center gap-1.5 px-4 py-2 rounded-lg font-semibold text-xs transition-all shadow-md ${
              isPlaying
                ? "bg-amber-500 text-slate-950 shadow-amber-500/20"
                : "bg-cyan-500 hover:bg-cyan-400 text-slate-950 shadow-cyan-500/20"
            } disabled:opacity-40 disabled:cursor-not-allowed`}
          >
            {isPlaying ? (
              <>
                <Pause className="h-4 w-4" />
                <span>Pause</span>
              </>
            ) : (
              <>
                <Play className="h-4 w-4" />
                <span>Play Simulation</span>
              </>
            )}
          </button>
          <button
            onClick={stepForward}
            disabled={currentStepIndex >= totalSteps || trajectory.length === 0}
            className="p-2 rounded-lg border border-border bg-secondary hover:bg-muted text-muted-foreground hover:text-foreground disabled:opacity-40 transition-colors"
            title={disabledHint || "Step Forward"}
          >
            <SkipForward className="h-4 w-4" />
          </button>
        </div>

        {/* Speed Controls */}
        <div className="flex items-center gap-1 p-1 rounded-lg bg-secondary/60 border border-border/50">
          {[0.5, 1, 2, 4].map((spd) => (
            <button
              key={spd}
              onClick={() => setPlaybackSpeed(spd)}
              className={`px-2 py-1 rounded text-xs font-mono font-medium transition-colors ${
                playbackSpeed === spd
                  ? "bg-cyan-500 text-slate-950 font-bold"
                  : "text-muted-foreground hover:text-foreground"
              }`}
            >
              {spd}×
            </button>
          ))}
        </div>

        {/* Layer Visibility Toggles */}
        <div className="flex items-center gap-1.5">
          <button
            onClick={toggleShowPath}
            className={`flex items-center gap-1 px-2.5 py-1.5 rounded-md text-xs font-medium border transition-colors ${
              showPath
                ? "bg-indigo-500/15 border-indigo-500/30 text-indigo-400"
                : "border-border bg-secondary/40 text-muted-foreground hover:text-foreground"
            }`}
            title="Show Final Path"
          >
            <Navigation className="h-3.5 w-3.5" />
            <span>Path</span>
          </button>

          <button
            onClick={toggleShowPolicy}
            className={`flex items-center gap-1 px-2.5 py-1.5 rounded-md text-xs font-medium border transition-colors ${
              showPolicy
                ? "bg-cyan-500/15 border-cyan-500/30 text-cyan-400"
                : "border-border bg-secondary/40 text-muted-foreground hover:text-foreground"
            }`}
            title="Show Policy Arrows"
          >
            <Activity className="h-3.5 w-3.5" />
            <span>Policy</span>
          </button>

          <button
            onClick={toggleShowValues}
            className={`flex items-center gap-1 px-2.5 py-1.5 rounded-md text-xs font-medium border transition-colors ${
              showValues
                ? "bg-cyan-500/15 border-cyan-500/30 text-cyan-400"
                : "border-border bg-secondary/40 text-muted-foreground hover:text-foreground"
            }`}
            title="Show Value Heatmap"
          >
            <Eye className="h-3.5 w-3.5" />
            <span>Values</span>
          </button>

          <button
            onClick={toggleShowVisited}
            className={`flex items-center gap-1 px-2.5 py-1.5 rounded-md text-xs font-medium border transition-colors ${
              showVisited
                ? "bg-emerald-500/15 border-emerald-500/30 text-emerald-400"
                : "border-border bg-secondary/40 text-muted-foreground hover:text-foreground"
            }`}
            title="Show Visited Footprints"
          >
            <Footprints className="h-3.5 w-3.5" />
            <span>Visited</span>
          </button>
        </div>
      </div>
    </div>
  );
};

