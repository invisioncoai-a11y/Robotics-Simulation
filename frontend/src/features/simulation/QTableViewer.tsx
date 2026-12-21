import React from "react";
import { Table, Award, ShieldAlert, Target, Compass } from "lucide-react";
import { CellCoordinate } from "../../types";

interface QTableViewerProps {
  rows: number;
  columns: number;
  startPosition: CellCoordinate;
  goalPosition: CellCoordinate;
  obstacles: CellCoordinate[];
  qTable?: Record<string, Record<string, number>> | null;
  selectedCell?: CellCoordinate | null;
  onSelectCell?: (cell: CellCoordinate) => void;
  seed?: number | null;
  algorithmName?: string;
}

const ACTIONS = [
  { key: "0", label: "UP", arrow: "↑" },
  { key: "1", label: "RIGHT", arrow: "→" },
  { key: "2", label: "DOWN", arrow: "↓" },
  { key: "3", label: "LEFT", arrow: "←" },
] as const;

export const QTableViewer: React.FC<QTableViewerProps> = ({
  rows,
  columns,
  startPosition,
  goalPosition,
  obstacles,
  qTable,
  selectedCell,
  onSelectCell,
  seed,
  algorithmName = "Model-Free RL",
}) => {
  const [internalCell, setInternalCell] = React.useState<CellCoordinate>(
    selectedCell || startPosition
  );

  React.useEffect(() => {
    if (selectedCell) {
      setInternalCell(selectedCell);
    }
  }, [selectedCell]);

  const activeCell = selectedCell || internalCell;

  const handleChooseCell = (r: number, c: number) => {
    setInternalCell([r, c]);
    onSelectCell?.([r, c]);
  };

  const obstacleSet = React.useMemo(
    () => new Set(obstacles.map(([r, c]) => `${r},${c}`)),
    [obstacles]
  );

  const validStates = React.useMemo(() => {
    const states: CellCoordinate[] = [];
    for (let r = 0; r < rows; r++) {
      for (let c = 0; c < columns; c++) {
        if (!obstacleSet.has(`${r},${c}`)) {
          states.push([r, c]);
        }
      }
    }
    return states;
  }, [rows, columns, obstacleSet]);

  if (!qTable || Object.keys(qTable).length === 0) {
    return (
      <div
        data-testid="q-table-empty"
        className="p-5 rounded-xl bg-card border border-border space-y-2"
      >
        <div className="flex items-center justify-between">
          <h3 className="text-sm font-bold text-foreground flex items-center gap-2">
            <Table className="h-4 w-4 text-cyan-400" />
            <span>Action-Value Q-Table Q(s, a)</span>
          </h3>
          <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-secondary text-muted-foreground border border-border">
            {algorithmName}
          </span>
        </div>
        <p className="text-xs text-muted-foreground leading-relaxed">
          No Q-table is available for this run. Model-based Dynamic Programming algorithms
          (Value Iteration and Policy Iteration) compute state values V(s) rather than Q(s, a)
          tables, or this historical record pre-dates Q-table storage.
        </p>
      </div>
    );
  }

  const activeKey = `${activeCell[0]},${activeCell[1]}`;
  const isActiveObstacle = obstacleSet.has(activeKey);
  const isActiveGoal =
    activeCell[0] === goalPosition[0] && activeCell[1] === goalPosition[1];
  const activeQ = qTable[activeKey];

  const getBestActionKey = (qRow?: Record<string, number>): string | null => {
    if (!qRow) return null;
    let bestKey: string | null = null;
    let bestVal = -Infinity;
    for (const act of ACTIONS) {
      const val = qRow[act.key];
      if (typeof val === "number" && val > bestVal) {
        bestVal = val;
        bestKey = act.key;
      }
    }
    return bestKey;
  };

  const activeBestKey = getBestActionKey(activeQ);

  return (
    <div
      data-testid="q-table-viewer"
      className="p-5 rounded-xl bg-card border border-border space-y-5"
    >
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
        <div>
          <h3 className="text-sm font-bold text-foreground flex items-center gap-2">
            <Table className="h-4 w-4 text-cyan-400" />
            <span>Action-Value Q-Table Q(s, a)</span>
          </h3>
          <p className="text-xs text-muted-foreground mt-0.5">
            Select any grid cell above or row below to inspect its 4 directional Q-values and greedy action.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <span className="text-[11px] font-mono px-2.5 py-0.5 rounded bg-cyan-500/10 text-cyan-400 border border-cyan-500/20 font-semibold">
            {algorithmName}
          </span>
          <span
            data-testid="q-table-seed-badge"
            className="text-[11px] font-mono px-2.5 py-0.5 rounded bg-secondary text-muted-foreground border border-border"
          >
            {seed !== null && seed !== undefined ? `Seed: ${seed}` : "Legacy Run (Seed Unspecified)"}
          </span>
        </div>
      </div>

      {/* Selected Cell Inspector Card */}
      <div className="p-4 rounded-xl bg-secondary/40 border border-border space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2 text-xs font-mono">
            <Compass className="h-4 w-4 text-cyan-400" />
            <span className="text-muted-foreground">Selected State:</span>
            <span data-testid="q-selected-cell" className="font-bold text-foreground">
              [{activeCell[0]}, {activeCell[1]}]
            </span>
            {activeCell[0] === startPosition[0] && activeCell[1] === startPosition[1] && (
              <span className="px-1.5 py-0.5 rounded bg-emerald-500/15 text-emerald-400 text-[10px] border border-emerald-500/20">
                START
              </span>
            )}
            {isActiveGoal && (
              <span className="inline-flex items-center gap-1 px-1.5 py-0.5 rounded bg-amber-500/15 text-amber-400 text-[10px] border border-amber-500/20">
                <Target className="h-3 w-3" /> TERMINAL GOAL
              </span>
            )}
            {isActiveObstacle && (
              <span className="inline-flex items-center gap-1 px-1.5 py-0.5 rounded bg-rose-500/15 text-rose-400 text-[10px] border border-rose-500/20">
                <ShieldAlert className="h-3 w-3" /> OBSTACLE
              </span>
            )}
          </div>

          {!isActiveObstacle && !isActiveGoal && activeBestKey && (
            <div className="flex items-center gap-1.5 text-xs font-mono text-emerald-400">
              <Award className="h-3.5 w-3.5" />
              <span>
                Best Action:{" "}
                <strong>
                  {ACTIONS.find((a) => a.key === activeBestKey)?.arrow}{" "}
                  {ACTIONS.find((a) => a.key === activeBestKey)?.label}
                </strong>
              </span>
            </div>
          )}
        </div>

        {isActiveObstacle ? (
          <div className="text-xs text-rose-300 font-mono">
            Obstacles are impassable walls and have no action-value entries.
          </div>
        ) : isActiveGoal ? (
          <div className="text-xs text-amber-300 font-mono">
            Goal state [{goalPosition[0]}, {goalPosition[1]}] is terminal/absorbing (continuation Q-values are 0.0000).
          </div>
        ) : (
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-2.5">
            {ACTIONS.map((act) => {
              const val = activeQ?.[act.key];
              const isBest = act.key === activeBestKey;
              return (
                <div
                  key={act.key}
                  data-testid={`q-cell-action-${act.label}`}
                  className={`p-3 rounded-lg border font-mono transition-colors ${
                    isBest
                      ? "bg-cyan-500/15 border-cyan-500/50 text-cyan-300 shadow-sm"
                      : "bg-card/80 border-border text-foreground"
                  }`}
                >
                  <div className="flex items-center justify-between text-[11px] mb-1">
                    <span className="font-bold">
                      {act.arrow} {act.label}
                    </span>
                    {isBest && (
                      <span className="text-[9px] uppercase px-1.5 py-0.5 rounded bg-cyan-500 text-slate-950 font-extrabold">
                        MAX
                      </span>
                    )}
                  </div>
                  <div className="text-sm font-bold">
                    {typeof val === "number" ? val.toFixed(4) : "—"}
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>

      {/* Full Valid States Table */}
      <div className="overflow-x-auto max-h-80 overflow-y-auto rounded-lg border border-border">
        <table className="w-full text-xs text-left border-collapse font-mono">
          <thead className="sticky top-0 z-10 bg-secondary text-muted-foreground border-b border-border">
            <tr>
              <th className="py-2 px-3">State (r, c)</th>
              <th className="py-2 px-3">↑ UP</th>
              <th className="py-2 px-3">→ RIGHT</th>
              <th className="py-2 px-3">↓ DOWN</th>
              <th className="py-2 px-3">← LEFT</th>
              <th className="py-2 px-3">Best π(s)</th>
            </tr>
          </thead>
          <tbody>
            {validStates.map(([r, c]) => {
              const key = `${r},${c}`;
              const isGoal = r === goalPosition[0] && c === goalPosition[1];
              const isStart = r === startPosition[0] && c === startPosition[1];
              const isSelected = r === activeCell[0] && c === activeCell[1];
              const rowQ = qTable[key];
              const bestKey = isGoal ? null : getBestActionKey(rowQ);
              const bestAction = ACTIONS.find((a) => a.key === bestKey);

              return (
                <tr
                  key={key}
                  onClick={() => handleChooseCell(r, c)}
                  className={`border-b border-border/50 cursor-pointer transition-colors ${
                    isSelected
                      ? "bg-cyan-500/15"
                      : "hover:bg-muted/30"
                  }`}
                >
                  <td className="py-2 px-3 font-semibold text-foreground whitespace-nowrap">
                    [{r}, {c}]
                    {isStart && (
                      <span className="ml-1.5 text-[9px] text-emerald-400">S</span>
                    )}
                    {isGoal && (
                      <span className="ml-1.5 text-[9px] text-amber-400">GOAL</span>
                    )}
                  </td>
                  {ACTIONS.map((act) => {
                    const val = rowQ?.[act.key];
                    const isBest = !isGoal && act.key === bestKey;
                    return (
                      <td
                        key={act.key}
                        className={`py-2 px-3 ${
                          isBest
                            ? "text-cyan-400 font-bold"
                            : "text-muted-foreground"
                        }`}
                      >
                        {isGoal
                          ? "0.0000"
                          : typeof val === "number"
                          ? val.toFixed(4)
                          : "—"}
                      </td>
                    );
                  })}
                  <td className="py-2 px-3">
                    {isGoal ? (
                      <span className="text-amber-400 text-[10px]">TERMINAL</span>
                    ) : bestAction ? (
                      <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded bg-cyan-500/10 text-cyan-400 border border-cyan-500/20 text-[11px] font-bold">
                        {bestAction.arrow} {bestAction.label}
                      </span>
                    ) : (
                      "—"
                    )}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
};
