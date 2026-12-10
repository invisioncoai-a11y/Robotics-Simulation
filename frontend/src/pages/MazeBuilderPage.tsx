import React from "react";
import { useParams, useNavigate } from "react-router-dom";
import { EditorToolbar } from "../features/maze-editor/EditorToolbar";
import { GridCanvas } from "../features/maze-editor/GridCanvas";
import { MazeSettingsPanel } from "../features/maze-editor/MazeSettingsPanel";
import { useMazeEditorStore } from "../stores/mazeEditorStore";
import { api } from "../services/api";
import { Compass, Sparkles, AlertCircle, ArrowLeft } from "lucide-react";

export const MazeBuilderPage: React.FC = () => {
  const { id } = useParams<{ id?: string }>();
  const navigate = useNavigate();
  const mazeId = id ? parseInt(id) : undefined;

  const { loadMaze, hoveredCell, rows, columns } = useMazeEditorStore();
  const [loading, setLoading] = React.useState(!!mazeId);
  const [notFound, setNotFound] = React.useState(false);

  React.useEffect(() => {
    if (mazeId) {
      setLoading(true);
      setNotFound(false);
      api.getMaze(mazeId)
        .then((m) => {
          loadMaze(m);
          setLoading(false);
        })
        .catch((err) => {
          console.error("Failed to load maze for editing:", err);
          setNotFound(true);
          setLoading(false);
        });
    }
  }, [mazeId, loadMaze]);

  if (notFound) {
    return (
      <div className="p-8 rounded-xl bg-card border border-rose-500/20 text-center space-y-4 max-w-lg mx-auto my-12">
        <AlertCircle className="h-10 w-10 text-rose-400 mx-auto" />
        <h2 className="text-base font-bold text-foreground">Maze Not Found</h2>
        <p className="text-xs text-muted-foreground">
          The requested maze #{mazeId} does not exist in the MySQL database.
        </p>
        <button
          onClick={() => navigate("/mazes")}
          className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-cyan-500 hover:bg-cyan-400 text-slate-950 text-xs font-bold transition-colors"
        >
          <ArrowLeft className="h-3.5 w-3.5" />
          Return to Mazes Library
        </button>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Title & Instructions Banner */}
      <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 p-5 rounded-xl bg-card border border-border">
        <div>
          <div className="flex items-center gap-2 mb-1">
            <span className="text-xs uppercase font-mono tracking-wider text-cyan-400 font-semibold">
              Interactive Grid Designer
            </span>
            {mazeId && (
              <span className="text-xs text-muted-foreground">• Editing #{mazeId}</span>
            )}
          </div>
          <h1 className="text-xl font-bold text-foreground">
            {mazeId ? "Edit Environment & Obstacles" : "Autonomous Maze Builder"}
          </h1>
          <p className="text-xs text-muted-foreground mt-0.5">
            Click or drag across cells to place walls, reposition start/goal locations, and test connectivity.
          </p>
        </div>

        {/* Hover Coordinate Live Indicator */}
        <div className="flex items-center gap-2 px-3 py-1.5 rounded-lg bg-secondary/80 border border-border text-xs font-mono">
          <Compass className="h-4 w-4 text-cyan-400" />
          <span className="text-muted-foreground">Cell:</span>
          <span className="font-bold text-foreground">
            {hoveredCell ? `[${hoveredCell[0]}, ${hoveredCell[1]}]` : "—"}
          </span>
          <span className="text-muted-foreground/60 text-[10px]">
            ({rows}×{columns})
          </span>
        </div>
      </div>

      {/* Editor Toolbar */}
      <EditorToolbar />

      {/* Main Grid Canvas & Settings Split Layout */}
      {loading ? (
        <div className="text-center py-16 text-muted-foreground text-sm font-mono">
          Loading maze geometry from MySQL database...
        </div>
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 items-start">
          <div className="lg:col-span-2">
            <GridCanvas interactive={true} />
          </div>
          <div className="lg:col-span-1">
            <MazeSettingsPanel
              mazeId={mazeId}
              onSaveSuccess={(newId) => {
                if (!mazeId) navigate(`/mazes/${newId}/edit`);
              }}
            />
          </div>
        </div>
      )}
    </div>
  );
};

