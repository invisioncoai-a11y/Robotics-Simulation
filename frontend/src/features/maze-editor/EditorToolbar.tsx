import React from "react";
import {
  Square,
  Eraser,
  Flag,
  Target,
  Undo2,
  Redo2,
  Trash2,
  ZoomIn,
  ZoomOut,
  Sparkles,
} from "lucide-react";
import { useMazeEditorStore, EditorTool } from "../../stores/mazeEditorStore";
import { api } from "../../services/api";

export const EditorToolbar: React.FC = () => {
  const {
    selectedTool,
    setSelectedTool,
    undoStack,
    redoStack,
    undo,
    redo,
    clearMaze,
    zoom,
    setZoom,
    rows,
    columns,
    setDimensions,
    loadMaze,
  } = useMazeEditorStore();

  const [loadingPreset, setLoadingPreset] = React.useState(false);

  const tools: Array<{ id: EditorTool; label: string; icon: React.FC<{ className?: string }> }> = [
    { id: "wall", label: "Wall", icon: Square },
    { id: "erase", label: "Erase", icon: Eraser },
    { id: "start", label: "Start", icon: Flag },
    { id: "goal", label: "Goal", icon: Target },
  ];

  const handlePresetSelect = async (preset: string) => {
    setLoadingPreset(true);
    try {
      const generated = await api.generateMaze({
        preset,
        rows,
        columns,
        seed: Math.floor(Math.random() * 10000),
        guarantee_reachable: true,
      });
      loadMaze(generated);
    } catch (err) {
      console.error("Failed to load preset:", err);
    } finally {
      setLoadingPreset(false);
    }
  };

  return (
    <div className="flex flex-wrap items-center justify-between gap-3 p-3 rounded-xl bg-card border border-border">
      {/* Tool Selection Group */}
      <div className="flex items-center gap-1.5 p-1 rounded-lg bg-secondary/60 border border-border/50">
        {tools.map(({ id, label, icon: Icon }) => {
          const isActive = selectedTool === id;
          return (
            <button
              key={id}
              onClick={() => setSelectedTool(id)}
              className={`flex items-center gap-1.5 px-3 py-1.5 rounded-md text-xs font-medium transition-all ${
                isActive
                  ? "bg-cyan-500 text-slate-950 font-bold shadow-md shadow-cyan-500/20"
                  : "text-muted-foreground hover:text-foreground hover:bg-muted/40"
              }`}
            >
              <Icon className="h-3.5 w-3.5" />
              {label}
            </button>
          );
        })}
      </div>

      {/* History & Clear Group */}
      <div className="flex items-center gap-1">
        <button
          onClick={undo}
          disabled={undoStack.length === 0}
          className="p-2 rounded-md border border-border bg-secondary/40 text-muted-foreground hover:text-foreground hover:bg-muted/40 disabled:opacity-30 disabled:cursor-not-allowed transition-colors"
          title="Undo"
        >
          <Undo2 className="h-4 w-4" />
        </button>
        <button
          onClick={redo}
          disabled={redoStack.length === 0}
          className="p-2 rounded-md border border-border bg-secondary/40 text-muted-foreground hover:text-foreground hover:bg-muted/40 disabled:opacity-30 disabled:cursor-not-allowed transition-colors"
          title="Redo"
        >
          <Redo2 className="h-4 w-4" />
        </button>
        <button
          onClick={clearMaze}
          className="flex items-center gap-1 px-2.5 py-1.5 rounded-md border border-rose-500/20 bg-rose-500/10 text-rose-400 hover:bg-rose-500/20 text-xs font-medium transition-colors"
          title="Clear all obstacles"
        >
          <Trash2 className="h-3.5 w-3.5" />
          <span>Clear</span>
        </button>
      </div>

      {/* Preset Generators */}
      <div className="flex items-center gap-1.5">
        <Sparkles className="h-4 w-4 text-cyan-400" />
        <span className="text-xs text-muted-foreground mr-1">Preset:</span>
        <select
          onChange={(e) => {
            if (e.target.value) {
              handlePresetSelect(e.target.value);
              e.target.value = "";
            }
          }}
          disabled={loadingPreset}
          className="px-2.5 py-1.5 rounded-md text-xs bg-secondary border border-border text-foreground hover:border-cyan-500/40 focus:outline-none focus:ring-1 focus:ring-cyan-500"
          defaultValue=""
        >
          <option value="" disabled>
            {loadingPreset ? "Generating..." : "Select Preset..."}
          </option>
          <option value="simple">Simple Maze</option>
          <option value="complex">Complex Serpentine</option>
          <option value="corridor">Corridor Maze</option>
          <option value="obstacle_dense">Dense Maze</option>
          <option value="random">Random (Guaranteed)</option>
          <option value="empty">Empty Grid</option>
        </select>
      </div>

      {/* Grid Dimension & Zoom Controls */}
      <div className="flex items-center gap-2">
        <div className="flex items-center gap-1 text-xs font-mono text-muted-foreground bg-secondary/60 px-2 py-1 rounded-md border border-border/50">
          <span>Grid:</span>
          <select
            value={`${rows}x${columns}`}
            onChange={(e) => {
              const [r, c] = e.target.value.split("x").map(Number);
              setDimensions(r, c);
            }}
            className="bg-transparent text-foreground focus:outline-none font-semibold cursor-pointer"
          >
            <option value="6x6" className="bg-slate-900">6 × 6</option>
            <option value="8x8" className="bg-slate-900">8 × 8 (AI630 Default)</option>
            <option value="10x10" className="bg-slate-900">10 × 10</option>
            <option value="12x12" className="bg-slate-900">12 × 12</option>
            <option value="16x16" className="bg-slate-900">16 × 16</option>
          </select>
        </div>

        <div className="flex items-center gap-1">
          <button
            onClick={() => setZoom(zoom - 0.1)}
            disabled={zoom <= 0.6}
            className="p-1.5 rounded-md border border-border bg-secondary/40 text-muted-foreground hover:text-foreground disabled:opacity-30 transition-colors"
            title="Zoom Out"
          >
            <ZoomOut className="h-3.5 w-3.5" />
          </button>
          <button
            onClick={() => setZoom(1.0)}
            className="px-1.5 py-1 text-[11px] font-mono rounded border border-border bg-secondary/40 text-muted-foreground hover:text-foreground transition-colors"
            title="Reset Zoom"
          >
            {Math.round(zoom * 100)}%
          </button>
          <button
            onClick={() => setZoom(zoom + 0.1)}
            disabled={zoom >= 1.8}
            className="p-1.5 rounded-md border border-border bg-secondary/40 text-muted-foreground hover:text-foreground disabled:opacity-30 transition-colors"
            title="Zoom In"
          >
            <ZoomIn className="h-3.5 w-3.5" />
          </button>
        </div>
      </div>
    </div>
  );
};

