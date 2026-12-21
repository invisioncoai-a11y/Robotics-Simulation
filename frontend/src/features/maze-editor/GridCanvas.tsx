import React, { useRef } from "react";
import { useMazeEditorStore } from "../../stores/mazeEditorStore";
import { Flag, Target, ShieldAlert, Bot } from "lucide-react";

interface GridCanvasProps {
  interactive?: boolean;
  robotPosition?: [number, number];
  visitedCells?: Array<[number, number]>;
  pathCells?: Array<[number, number]>;
  policy?: Record<string, number>;
  valueTable?: Record<string, number>;
  showPolicyArrows?: boolean;
  showValues?: boolean;
  highlightedCell?: [number, number] | null;
  onCellClick?: (r: number, c: number) => void;
}

const ACTION_ARROWS: Record<number, string> = {
  0: "↑", // UP
  1: "→", // RIGHT
  2: "↓", // DOWN
  3: "←", // LEFT
};

export const GridCanvas: React.FC<GridCanvasProps> = ({
  interactive = true,
  robotPosition,
  visitedCells = [],
  pathCells = [],
  policy,
  valueTable,
  showPolicyArrows = false,
  showValues = false,
  highlightedCell = null,
  onCellClick,
}) => {
  const {
    rows,
    columns,
    start_position,
    goal_position,
    obstacles,
    isMouseDown,
    zoom,
    setIsMouseDown,
    setHoveredCell,
    handleCellInteraction,
  } = useMazeEditorStore();

  const obstacleSet = React.useMemo(() => {
    return new Set(obstacles.map(([r, c]) => `${r},${c}`));
  }, [obstacles]);

  const visitedSet = React.useMemo(() => {
    return new Set(visitedCells.map(([r, c]) => `${r},${c}`));
  }, [visitedCells]);

  const pathSet = React.useMemo(() => {
    return new Set(pathCells.map(([r, c]) => `${r},${c}`));
  }, [pathCells]);

  // Compute min and max values for heatmap scaling
  const { minVal, maxVal } = React.useMemo(() => {
    if (!valueTable || Object.keys(valueTable).length === 0) {
      return { minVal: 0, maxVal: 100 };
    }
    const vals = Object.values(valueTable);
    return {
      minVal: Math.min(...vals),
      maxVal: Math.max(...vals),
    };
  }, [valueTable]);

  const handleMouseDown = (r: number, c: number) => {
    if (!interactive) return;
    setIsMouseDown(true);
    handleCellInteraction(r, c);
  };

  const handleMouseEnter = (r: number, c: number) => {
    setHoveredCell([r, c]);
    if (!interactive || !isMouseDown) return;
    handleCellInteraction(r, c);
  };

  const handleMouseUp = () => {
    if (interactive) setIsMouseDown(false);
  };

  // Determine cell size based on grid dimension
  const cellSize = Math.max(32, Math.min(64, Math.floor(520 / Math.max(rows, columns)))) * zoom;

  return (
    <div
      className="relative select-none flex items-center justify-center p-4 overflow-auto rounded-xl bg-slate-950/60 border border-border shadow-inner"
      onMouseUp={handleMouseUp}
      onMouseLeave={() => {
        handleMouseUp();
        setHoveredCell(null);
      }}
    >
      <div
        className="grid gap-[2px] bg-slate-800/80 p-2 rounded-lg border border-slate-700/60 shadow-2xl transition-transform"
        style={{
          gridTemplateRows: `repeat(${rows}, ${cellSize}px)`,
          gridTemplateColumns: `repeat(${columns}, ${cellSize}px)`,
        }}
      >
        {Array.from({ length: rows }).map((_, r) =>
          Array.from({ length: columns }).map((_, c) => {
            const cellKey = `${r},${c}`;
            const isStart = start_position[0] === r && start_position[1] === c;
            const isGoal = goal_position[0] === r && goal_position[1] === c;
            const isObstacle = obstacleSet.has(cellKey);
            const isRobotHere = robotPosition && robotPosition[0] === r && robotPosition[1] === c;
            const isVisited = visitedSet.has(cellKey);
            const isPath = pathSet.has(cellKey);
            const isHighlighted = highlightedCell && highlightedCell[0] === r && highlightedCell[1] === c;

            // Policy action & arrow
            const action = policy?.[cellKey];
            const arrow = action !== undefined ? ACTION_ARROWS[action] : null;

            // Heatmap background calculation
            const cellValue = valueTable?.[cellKey];
            let heatmapBg = "";
            if (showValues && cellValue !== undefined && !isObstacle && !isGoal) {
              const norm = maxVal > minVal ? (cellValue - minVal) / (maxVal - minVal) : 0.5;
              const alpha = Math.max(0.1, Math.min(0.7, norm * 0.8));
              heatmapBg = `rgba(6, 182, 212, ${alpha})`;
            }

            return (
              <div
                key={cellKey}
                onMouseDown={() => handleMouseDown(r, c)}
                onMouseEnter={() => handleMouseEnter(r, c)}
                onClick={() => {
                  if (!interactive && onCellClick) {
                    onCellClick(r, c);
                  }
                }}
                style={{
                  width: `${cellSize}px`,
                  height: `${cellSize}px`,
                  backgroundColor: heatmapBg || undefined,
                }}
                className={`relative flex flex-col items-center justify-center text-xs font-mono rounded transition-colors duration-150 ${
                  isObstacle
                    ? "bg-slate-900 border border-slate-950 text-slate-600 shadow-inner"
                    : isGoal
                    ? "bg-amber-500/20 border-2 border-amber-400 text-amber-300 font-bold shadow-lg shadow-amber-500/10"
                    : isStart
                    ? "bg-emerald-500/20 border-2 border-emerald-400 text-emerald-300 font-bold shadow-lg shadow-emerald-500/10"
                    : isRobotHere
                    ? "bg-cyan-500/30 border-2 border-cyan-400"
                    : isPath
                    ? "bg-indigo-500/25 border border-indigo-400/50"
                    : isVisited
                    ? "bg-cyan-950/40 border border-cyan-900/30"
                    : "bg-slate-900/50 border border-slate-800 hover:border-cyan-500/40 hover:bg-slate-800/60"
                } ${isHighlighted ? "ring-2 ring-cyan-400 ring-offset-2 ring-offset-slate-950" : ""} ${
                  interactive || onCellClick ? "cursor-pointer" : "cursor-default"
                }`}
              >
                {/* Robot animation avatar */}
                {isRobotHere && (
                  <div className="absolute inset-0 z-30 flex items-center justify-center animate-pulse">
                    <div className="h-4/5 w-4/5 rounded-full bg-gradient-to-tr from-cyan-500 to-blue-600 flex items-center justify-center shadow-lg shadow-cyan-500/50 ring-2 ring-white">
                      <Bot className="h-4 w-4 text-white animate-spin-slow" />
                    </div>
                  </div>
                )}

                {/* Start Flag */}
                {isStart && !isRobotHere && (
                  <div className="flex flex-col items-center">
                    <Flag className="h-4 w-4 text-emerald-400" />
                    <span className="text-[9px] uppercase font-bold tracking-wider">Start</span>
                  </div>
                )}

                {/* Goal Trophy */}
                {isGoal && !isRobotHere && (
                  <div className="flex flex-col items-center">
                    <Target className="h-4 w-4 text-amber-400" />
                    <span className="text-[9px] uppercase font-bold tracking-wider">Goal</span>
                  </div>
                )}

                {/* Obstacle Icon */}
                {isObstacle && (
                  <div className="flex items-center justify-center opacity-50">
                    <ShieldAlert className="h-3.5 w-3.5" />
                  </div>
                )}

                {/* Policy Arrow */}
                {showPolicyArrows && arrow && !isObstacle && !isGoal && !isRobotHere && (
                  <span className="text-sm font-bold text-cyan-400 drop-shadow">
                    {arrow}
                  </span>
                )}

                {/* State Value label */}
                {showValues && cellValue !== undefined && !isObstacle && !isRobotHere && (
                  <span className="text-[9px] text-muted-foreground/80 font-mono tracking-tighter">
                    {cellValue.toFixed(1)}
                  </span>
                )}

                {/* Coordinate subtle water-mark */}
                {!isStart && !isGoal && !isObstacle && !isRobotHere && !arrow && (
                  <span className="text-[8px] text-slate-600/50 select-none">
                    {r},{c}
                  </span>
                )}
              </div>
            );
          })
        )}
      </div>
    </div>
  );
};

