import React from "react";
import { Layers, ChevronLeft, ChevronRight, CheckCircle2, Info } from "lucide-react";
import { DiagnosticSnapshot } from "../../types";

interface IterationSnapshotViewerProps {
  snapshots?: DiagnosticSnapshot[];
  algorithmName?: string;
  selectedSnapshotIndex: number | null;
  onSelectSnapshotIndex: (idx: number | null) => void;
  threshold?: number | null;
  converged?: boolean;
}

export const IterationSnapshotViewer: React.FC<IterationSnapshotViewerProps> = ({
  snapshots = [],
  algorithmName = "Dynamic Programming",
  selectedSnapshotIndex,
  onSelectSnapshotIndex,
  threshold,
  converged,
}) => {
  if (!snapshots || snapshots.length === 0) {
    return null;
  }

  const effectiveIdx =
    selectedSnapshotIndex !== null &&
    selectedSnapshotIndex >= 0 &&
    selectedSnapshotIndex < snapshots.length
      ? selectedSnapshotIndex
      : snapshots.length - 1;

  const currentSnap = snapshots[effectiveIdx];
  const isFinalSnapshot =
    currentSnap.is_final || effectiveIdx === snapshots.length - 1;
  const hasPolicy = Boolean(
    currentSnap.policy && Object.keys(currentSnap.policy).length > 0
  );

  return (
    <div
      data-testid="iteration-snapshot-viewer"
      className="p-4 rounded-xl bg-card border border-border space-y-3"
    >
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <Layers className="h-4 w-4 text-indigo-400" />
          <h4 className="text-xs font-bold text-foreground uppercase font-mono tracking-wider">
            {algorithmName} — Saved Iteration Snapshots
          </h4>
        </div>

        <div className="flex flex-wrap items-center gap-2 text-[11px] font-mono">
          {threshold !== null && threshold !== undefined && (
            <span className="px-2 py-0.5 rounded bg-secondary border border-border text-muted-foreground">
              θ = {threshold}
            </span>
          )}
          <span
            className={`inline-flex items-center gap-1 px-2 py-0.5 rounded border font-semibold ${
              isFinalSnapshot
                ? "bg-emerald-500/10 text-emerald-400 border-emerald-500/20"
                : "bg-indigo-500/10 text-indigo-300 border-indigo-500/20"
            }`}
          >
            {isFinalSnapshot && converged !== false && (
              <CheckCircle2 className="h-3 w-3" />
            )}
            {isFinalSnapshot
              ? "Final Converged Sweep"
              : "Intermediate Sweep"}
          </span>
        </div>
      </div>

      {/* Iteration Controls & Slider */}
      <div className="flex flex-col sm:flex-row sm:items-center gap-3">
        <div className="flex items-center gap-1.5 shrink-0">
          <button
            type="button"
            data-testid="snapshot-prev-btn"
            onClick={() => onSelectSnapshotIndex(Math.max(0, effectiveIdx - 1))}
            disabled={effectiveIdx <= 0}
            className="p-1.5 rounded-md border border-border bg-secondary hover:bg-muted text-muted-foreground hover:text-foreground disabled:opacity-30 transition-colors"
            title="Previous Saved Iteration"
          >
            <ChevronLeft className="h-4 w-4" />
          </button>
          <button
            type="button"
            data-testid="snapshot-next-btn"
            onClick={() =>
              onSelectSnapshotIndex(
                Math.min(snapshots.length - 1, effectiveIdx + 1)
              )
            }
            disabled={effectiveIdx >= snapshots.length - 1}
            className="p-1.5 rounded-md border border-border bg-secondary hover:bg-muted text-muted-foreground hover:text-foreground disabled:opacity-30 transition-colors"
            title="Next Saved Iteration"
          >
            <ChevronRight className="h-4 w-4" />
          </button>
          <button
            type="button"
            onClick={() => onSelectSnapshotIndex(snapshots.length - 1)}
            disabled={effectiveIdx === snapshots.length - 1}
            className="px-2.5 py-1 rounded-md border border-border bg-secondary hover:bg-muted text-[11px] font-mono text-cyan-400 disabled:opacity-40 transition-colors"
          >
            Jump to Final
          </button>
        </div>

        <div className="flex-1">
          <input
            type="range"
            aria-label="Iteration snapshot slider"
            min={0}
            max={Math.max(0, snapshots.length - 1)}
            value={effectiveIdx}
            onChange={(e) => onSelectSnapshotIndex(parseInt(e.target.value, 10))}
            className="w-full accent-indigo-500 cursor-pointer"
          />
        </div>

        <div className="flex flex-wrap items-center gap-3 text-xs font-mono shrink-0">
          <span data-testid="snapshot-iteration-label" className="text-foreground font-bold">
            Iteration {currentSnap.iteration}
          </span>
          <span className="text-muted-foreground">
            ({effectiveIdx + 1}/{snapshots.length})
          </span>
          <span className="text-indigo-300">
            Δ ={" "}
            {currentSnap.delta !== null && currentSnap.delta !== undefined
              ? currentSnap.delta
              : "N/A"}
          </span>
          {currentSnap.policy_changes !== null &&
            currentSnap.policy_changes !== undefined && (
              <span className="text-cyan-400">
                Policy Δ: {currentSnap.policy_changes}
              </span>
            )}
        </div>
      </div>

      {!hasPolicy && (
        <div className="flex items-center gap-2 text-[11px] text-amber-300 bg-amber-500/10 border border-amber-500/20 rounded-lg px-3 py-1.5">
          <Info className="h-3.5 w-3.5 shrink-0" />
          <span>
            Policy arrows were not recorded for this historical intermediate snapshot; displaying saved V(s) values only.
          </span>
        </div>
      )}
    </div>
  );
};
