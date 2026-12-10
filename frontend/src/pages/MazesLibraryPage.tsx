import React from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  Grid,
  Plus,
  PlaySquare,
  Edit3,
  Copy,
  Trash2,
  Download,
  Sliders,
  DollarSign,
  AlertTriangle,
  Search,
  Filter,
} from "lucide-react";
import { api } from "../services/api";
import { Maze } from "../types";

export const MazesLibraryPage: React.FC = () => {
  const navigate = useNavigate();
  const [mazes, setMazes] = React.useState<Maze[]>([]);
  const [loading, setLoading] = React.useState(true);
  const [deleteTarget, setDeleteTarget] = React.useState<Maze | null>(null);
  const [searchQuery, setSearchQuery] = React.useState("");
  const [dimensionFilter, setDimensionFilter] = React.useState<string>("all");

  const filteredMazes = React.useMemo(() => {
    return mazes.filter((m) => {
      const matchesSearch =
        m.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
        (m.description || "").toLowerCase().includes(searchQuery.toLowerCase());
      const matchesDim =
        dimensionFilter === "all" || `${m.rows}x${m.columns}` === dimensionFilter;
      return matchesSearch && matchesDim;
    });
  }, [mazes, searchQuery, dimensionFilter]);

  const fetchMazes = React.useCallback(() => {
    setLoading(true);
    api.getMazes()
      .then((data: Maze[]) => {
        setMazes(data);
        setLoading(false);
      })
      .catch((err: any) => {
        console.error("Failed to fetch mazes:", err);
        setLoading(false);
      });
  }, []);

  React.useEffect(() => {
    fetchMazes();
  }, [fetchMazes]);

  const handleDuplicate = async (maze: Maze) => {
    try {
      const copyPayload = {
        name: `${maze.name} (Copy)`,
        description: maze.description,
        rows: maze.rows,
        columns: maze.columns,
        start_position: maze.start_position,
        goal_position: maze.goal_position,
        obstacles: maze.obstacles,
        movement_dynamics: maze.movement_dynamics,
        rewards: maze.rewards,
      };
      await api.createMaze(copyPayload);
      fetchMazes();
    } catch (err) {
      alert("Failed to duplicate maze");
    }
  };

  const confirmDelete = async () => {
    if (!deleteTarget?.id) return;
    try {
      await api.deleteMaze(deleteTarget.id);
      setDeleteTarget(null);
      fetchMazes();
    } catch (err) {
      alert("Failed to delete maze");
    }
  };

  const handleExportJson = (maze: Maze) => {
    const blob = new Blob([JSON.stringify(maze, null, 2)], {
      type: "application/json",
    });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `${maze.name.toLowerCase().replace(/\s+/g, "_")}.json`;
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 p-5 rounded-xl bg-card border border-border">
        <div>
          <h1 className="text-xl font-bold text-foreground">Saved Mazes Library</h1>
          <p className="text-xs text-muted-foreground mt-0.5">
            Manage environments persisted in MySQL database for autonomous robot navigation
          </p>
        </div>

        <Link
          to="/mazes/new"
          className="flex items-center gap-2 px-4 py-2 rounded-lg bg-cyan-500 hover:bg-cyan-400 text-slate-950 font-bold text-xs shadow-md shadow-cyan-500/20 transition-all"
        >
          <Plus className="h-4 w-4 stroke-[3]" />
          <span>Design New Maze</span>
        </Link>
      </div>

      {/* Search and Filters Bar */}
      <div className="flex flex-col sm:flex-row items-stretch sm:items-center justify-between gap-3 p-3 rounded-xl bg-card border border-border">
        <div className="relative flex-1">
          <Search className="absolute left-3 top-2.5 h-4 w-4 text-muted-foreground" />
          <input
            type="text"
            placeholder="Search mazes by name or description..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="w-full pl-9 pr-4 py-2 rounded-lg bg-secondary border border-border text-foreground text-xs placeholder:text-muted-foreground focus:outline-none focus:ring-1 focus:ring-cyan-500"
          />
        </div>
        <div className="flex items-center gap-2">
          <Filter className="h-4 w-4 text-muted-foreground" />
          <select
            value={dimensionFilter}
            onChange={(e) => setDimensionFilter(e.target.value)}
            className="px-3 py-2 rounded-lg bg-secondary border border-border text-foreground text-xs focus:outline-none focus:ring-1 focus:ring-cyan-500 font-medium"
          >
            <option value="all">All Dimensions</option>
            <option value="6x6">6 × 6</option>
            <option value="8x8">8 × 8</option>
            <option value="10x10">10 × 10</option>
            <option value="12x12">12 × 12</option>
            <option value="16x16">16 × 16</option>
          </select>
        </div>
      </div>

      {/* Mazes Grid */}
      {loading ? (
        <div className="text-center py-16 text-muted-foreground text-sm font-mono">
          Loading persisted mazes from MySQL...
        </div>
      ) : filteredMazes.length === 0 ? (
        <div className="text-center py-16 p-8 rounded-xl bg-card border border-border border-dashed space-y-3">
          <Grid className="h-10 w-10 text-muted-foreground mx-auto opacity-50" />
          <h3 className="text-sm font-semibold text-foreground">No matching mazes found</h3>
          <p className="text-xs text-muted-foreground max-w-sm mx-auto">
            {mazes.length === 0
              ? "Get started by creating your first custom grid-world maze or loading an academic benchmark preset."
              : "Try adjusting your search query or dimension filter."}
          </p>
          <Link
            to="/mazes/new"
            className="inline-flex items-center gap-2 px-4 py-2 rounded-md bg-primary text-primary-foreground text-xs font-medium"
          >
            Create First Maze
          </Link>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
          {filteredMazes.map((maze) => (
            <div
              key={maze.id}
              className="p-5 rounded-xl bg-card border border-border hover:border-cyan-500/40 transition-all flex flex-col justify-between space-y-4 shadow-md"
            >
              <div>
                <div className="flex items-start justify-between gap-2 mb-1.5">
                  <h3 className="text-sm font-bold text-foreground hover:text-cyan-400 cursor-pointer"
                    onClick={() => navigate(`/simulation?maze_id=${maze.id}`)}
                  >
                    {maze.name}
                  </h3>
                  <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-secondary text-muted-foreground font-semibold shrink-0">
                    {maze.rows} × {maze.columns}
                  </span>
                </div>
                <p className="text-xs text-muted-foreground line-clamp-2">
                  {maze.description || "Simulated grid-world benchmark environment."}
                </p>
              </div>

              {/* Specs Badge Strip */}
              <div className="grid grid-cols-2 gap-2 text-[11px] font-mono p-2.5 rounded-lg bg-secondary/50 border border-border/40">
                <div className="flex items-center gap-1.5 text-muted-foreground">
                  <Grid className="h-3 w-3 text-cyan-400" />
                  <span>{maze.obstacles.length} Obstacles</span>
                </div>
                <div className="flex items-center gap-1.5 text-muted-foreground">
                  <Sliders className="h-3 w-3 text-indigo-400" />
                  <span>Slip: {maze.movement_dynamics.slip_left_prob + maze.movement_dynamics.slip_right_prob > 0 ? "Stochastic" : "Deterministic"}</span>
                </div>
                <div className="flex items-center gap-1.5 text-muted-foreground">
                  <DollarSign className="h-3 w-3 text-emerald-400" />
                  <span>Goal: +{maze.rewards.goal_reward}</span>
                </div>
                <div className="flex items-center gap-1.5 text-muted-foreground">
                  <span className="text-rose-400">⚡ Bump: {maze.rewards.collision_penalty}</span>
                </div>
              </div>

              {/* Action Toolbar */}
              <div className="pt-3 border-t border-border/60 flex items-center justify-between gap-1">
                <Link
                  to={`/simulation?maze_id=${maze.id}`}
                  className="flex items-center gap-1 px-3 py-1.5 rounded-md bg-cyan-500/10 hover:bg-cyan-500/20 text-cyan-400 text-xs font-semibold transition-colors"
                >
                  <PlaySquare className="h-3.5 w-3.5" />
                  <span>Simulate</span>
                </Link>

                <div className="flex items-center gap-1">
                  <Link
                    to={`/mazes/${maze.id}/edit`}
                    className="p-1.5 rounded-md border border-border bg-secondary hover:bg-muted text-muted-foreground hover:text-foreground transition-colors"
                    title="Edit in Maze Builder"
                  >
                    <Edit3 className="h-3.5 w-3.5" />
                  </Link>

                  <button
                    onClick={() => handleDuplicate(maze)}
                    className="p-1.5 rounded-md border border-border bg-secondary hover:bg-muted text-muted-foreground hover:text-foreground transition-colors"
                    title="Duplicate Maze"
                  >
                    <Copy className="h-3.5 w-3.5" />
                  </button>

                  <button
                    onClick={() => handleExportJson(maze)}
                    className="p-1.5 rounded-md border border-border bg-secondary hover:bg-muted text-muted-foreground hover:text-foreground transition-colors"
                    title="Export JSON"
                  >
                    <Download className="h-3.5 w-3.5" />
                  </button>

                  <button
                    onClick={() => setDeleteTarget(maze)}
                    className="p-1.5 rounded-md border border-rose-500/20 bg-rose-500/10 hover:bg-rose-500/20 text-rose-400 transition-colors"
                    title="Delete Maze"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                  </button>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Delete Confirmation Modal */}
      {deleteTarget && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/80 backdrop-blur-sm">
          <div className="max-w-md w-full p-6 rounded-2xl bg-card border border-border shadow-2xl space-y-4">
            <div className="flex items-center gap-3 text-rose-400">
              <div className="p-2 rounded-full bg-rose-500/10 border border-rose-500/20">
                <AlertTriangle className="h-5 w-5" />
              </div>
              <h3 className="text-base font-bold text-foreground">Delete Maze?</h3>
            </div>

            <p className="text-xs text-muted-foreground leading-relaxed">
              Are you sure you want to permanently delete{" "}
              <strong className="text-foreground">"{deleteTarget.name}"</strong>? This will remove the maze record from the MySQL database.
            </p>

            <div className="flex items-center justify-end gap-2 pt-2">
              <button
                onClick={() => setDeleteTarget(null)}
                className="px-4 py-2 rounded-lg border border-border bg-secondary hover:bg-muted text-xs font-medium text-foreground transition-colors"
              >
                Cancel
              </button>
              <button
                onClick={confirmDelete}
                className="px-4 py-2 rounded-lg bg-rose-500 hover:bg-rose-600 text-white text-xs font-bold transition-colors shadow-md shadow-rose-500/20"
              >
                Confirm Delete
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
