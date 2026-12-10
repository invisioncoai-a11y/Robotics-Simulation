import React from "react";
import { useNavigate } from "react-router-dom";
import {
  Save,
  Download,
  Upload,
  CheckCircle2,
  AlertTriangle,
  Play,
  Settings2,
  Sliders,
  DollarSign,
} from "lucide-react";
import { useMazeEditorStore } from "../../stores/mazeEditorStore";
import { api } from "../../services/api";

interface MazeSettingsPanelProps {
  mazeId?: number;
  onSaveSuccess?: (id: number) => void;
}

export const MazeSettingsPanel: React.FC<MazeSettingsPanelProps> = ({
  mazeId,
  onSaveSuccess,
}) => {
  const navigate = useNavigate();
  const fileInputRef = React.useRef<HTMLInputElement>(null);

  const {
    name,
    setName,
    description,
    setDescription,
    rows,
    columns,
    start_position,
    goal_position,
    obstacles,
    movement_dynamics,
    rewards,
    setMovementDynamics,
    setRewards,
    loadMaze,
  } = useMazeEditorStore();

  const [saving, setSaving] = React.useState(false);
  const [saveMessage, setSaveMessage] = React.useState<string | null>(null);
  const [validationResult, setValidationResult] = React.useState<{
    is_valid: boolean;
    is_reachable: boolean;
    shortest_path_length: number | null;
    errors: string[];
  }>({
    is_valid: true,
    is_reachable: true,
    shortest_path_length: 14,
    errors: [],
  });

  // Real-time backend validation check debounced
  React.useEffect(() => {
    const timer = setTimeout(() => {
      api.validateMaze({
        rows,
        columns,
        start_position,
        goal_position,
        obstacles,
      })
        .then((res) => {
          setValidationResult(res);
        })
        .catch((err) => {
          console.error("Validation error:", err);
        });
    }, 250);

    return () => clearTimeout(timer);
  }, [rows, columns, start_position, goal_position, obstacles]);

  // Probability sum check
  const totalProb =
    movement_dynamics.intended_prob +
    movement_dynamics.slip_left_prob +
    movement_dynamics.slip_right_prob;
  const isProbValid = Math.abs(totalProb - 1.0) < 0.001;

  const handleSave = async () => {
    if (!validationResult.is_valid || !isProbValid) return;

    setSaving(true);
    setSaveMessage(null);
    try {
      const payload = {
        name,
        description,
        rows,
        columns,
        start_position,
        goal_position,
        obstacles,
        movement_dynamics,
        rewards,
      };

      let savedId: number;
      if (mazeId) {
        const updated = await api.updateMaze(mazeId, payload);
        savedId = updated.id!;
        setSaveMessage("Saved changes to MySQL database!");
      } else {
        const created = await api.createMaze(payload);
        savedId = created.id!;
        setSaveMessage("Maze successfully saved in MySQL!");
        if (onSaveSuccess) onSaveSuccess(savedId);
      }
      setTimeout(() => setSaveMessage(null), 3500);
    } catch (err: any) {
      setSaveMessage(`Save failed: ${err.message}`);
    } finally {
      setSaving(false);
    }
  };

  const handleExportJson = () => {
    const data = {
      name,
      description,
      rows,
      columns,
      start_position,
      goal_position,
      obstacles,
      movement_dynamics,
      rewards,
    };
    const blob = new Blob([JSON.stringify(data, null, 2)], {
      type: "application/json",
    });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `${name.toLowerCase().replace(/\s+/g, "_")}_maze.json`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const handleImportJson = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;

    const reader = new FileReader();
    reader.onload = (event) => {
      try {
        const parsed = JSON.parse(event.target?.result as string);
        if (parsed.rows && parsed.columns && parsed.start_position && parsed.goal_position) {
          loadMaze(parsed);
        } else {
          alert("Invalid maze JSON structure.");
        }
      } catch (err) {
        alert("Could not parse JSON file.");
      }
    };
    reader.readAsText(file);
    e.target.value = "";
  };

  const handleSendToSimulation = () => {
    navigate("/simulation");
  };

  return (
    <div className="space-y-6 p-5 rounded-xl bg-card border border-border">
      {/* Maze Metadata */}
      <div>
        <h3 className="text-sm font-semibold text-foreground flex items-center gap-2 mb-3">
          <Settings2 className="h-4 w-4 text-cyan-400" />
          Maze Configuration
        </h3>
        <div className="space-y-3">
          <div>
            <label htmlFor="maze_name" className="block text-xs font-medium text-muted-foreground mb-1">
              Maze Name
            </label>
            <input
              id="maze_name"
              type="text"
              value={name}
              onChange={(e) => setName(e.target.value)}
              className="w-full px-3 py-1.5 rounded-md text-xs bg-secondary border border-border text-foreground focus:outline-none focus:ring-1 focus:ring-cyan-500 font-medium"
            />
          </div>
          <div>
            <label htmlFor="maze_description" className="block text-xs font-medium text-muted-foreground mb-1">
              Description
            </label>
            <textarea
              id="maze_description"
              rows={2}
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              placeholder="Academic context, obstacle patterns..."
              className="w-full px-3 py-1.5 rounded-md text-xs bg-secondary border border-border text-foreground focus:outline-none focus:ring-1 focus:ring-cyan-500 resize-none"
            />
          </div>
        </div>
      </div>

      {/* Connectivity & Reachability Status */}
      <div className="pt-2 border-t border-border/60">
        <div
          className={`flex items-start gap-2.5 p-3 rounded-lg border text-xs ${
            validationResult.is_reachable
              ? "bg-emerald-500/10 border-emerald-500/20 text-emerald-300"
              : "bg-rose-500/10 border-rose-500/20 text-rose-300"
          }`}
        >
          {validationResult.is_reachable ? (
            <CheckCircle2 className="h-4 w-4 text-emerald-400 mt-0.5 shrink-0" />
          ) : (
            <AlertTriangle className="h-4 w-4 text-rose-400 mt-0.5 shrink-0" />
          )}
          <div>
            <span className="font-semibold block">
              {validationResult.is_reachable
                ? "Connectivity Valid: Path Exists"
                : "Invalid: Goal is Blocked"}
            </span>
            <span className="text-[11px] opacity-80">
              {validationResult.is_reachable
                ? `Shortest path BFS distance: ${validationResult.shortest_path_length} steps (${obstacles.length} obstacles placed).`
                : "Obstacles completely block all routes between Start and Goal."}
            </span>
          </div>
        </div>
      </div>

      {/* Movement Dynamics (Stochastic Slip) */}
      <div className="pt-2 border-t border-border/60">
        <div className="flex items-center justify-between mb-3">
          <h4 className="text-xs font-semibold text-foreground flex items-center gap-1.5">
            <Sliders className="h-3.5 w-3.5 text-indigo-400" />
            Transition Dynamics (Slip)
          </h4>
          <span
            className={`text-[10px] font-mono px-2 py-0.5 rounded ${
              isProbValid
                ? "bg-emerald-500/10 text-emerald-400 border border-emerald-500/20"
                : "bg-rose-500/10 text-rose-400 border border-rose-500/20"
            }`}
          >
            Sum: {totalProb.toFixed(2)}
          </span>
        </div>

        <div className="space-y-2.5 text-xs">
          <div>
            <div className="flex justify-between text-muted-foreground text-[11px] mb-1">
              <label htmlFor="intended_prob">Intended Direction:</label>
              <span className="font-mono text-cyan-400 font-semibold">
                {movement_dynamics.intended_prob.toFixed(2)}
              </span>
            </div>
            <input
              id="intended_prob"
              type="range"
              min="0"
              max="1"
              step="0.05"
              value={movement_dynamics.intended_prob}
              onChange={(e) =>
                setMovementDynamics({ intended_prob: parseFloat(e.target.value) })
              }
              className="w-full accent-cyan-500 cursor-pointer"
            />
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <div className="flex justify-between text-muted-foreground text-[11px] mb-1">
                <label htmlFor="slip_left_prob">Slip Left:</label>
                <span className="font-mono text-indigo-400">
                  {movement_dynamics.slip_left_prob.toFixed(2)}
                </span>
              </div>
              <input
                id="slip_left_prob"
                type="range"
                min="0"
                max="0.5"
                step="0.05"
                value={movement_dynamics.slip_left_prob}
                onChange={(e) =>
                  setMovementDynamics({ slip_left_prob: parseFloat(e.target.value) })
                }
                className="w-full accent-indigo-500 cursor-pointer"
              />
            </div>
            <div>
              <div className="flex justify-between text-muted-foreground text-[11px] mb-1">
                <label htmlFor="slip_right_prob">Slip Right:</label>
                <span className="font-mono text-indigo-400">
                  {movement_dynamics.slip_right_prob.toFixed(2)}
                </span>
              </div>
              <input
                id="slip_right_prob"
                type="range"
                min="0"
                max="0.5"
                step="0.05"
                value={movement_dynamics.slip_right_prob}
                onChange={(e) =>
                  setMovementDynamics({ slip_right_prob: parseFloat(e.target.value) })
                }
                className="w-full accent-indigo-500 cursor-pointer"
              />
            </div>
          </div>
        </div>
      </div>

      {/* MDP Reward Structure */}
      <div className="pt-2 border-t border-border/60">
        <h4 className="text-xs font-semibold text-foreground flex items-center gap-1.5 mb-3">
          <DollarSign className="h-3.5 w-3.5 text-amber-400" />
          MDP Reward Specification
        </h4>

        <div className="grid grid-cols-3 gap-2 text-xs">
          <div>
            <label htmlFor="step_reward" className="block text-[11px] text-muted-foreground mb-1">
              Step Penalty
            </label>
            <input
              id="step_reward"
              type="number"
              step="0.5"
              value={rewards.step_reward}
              onChange={(e) =>
                setRewards({ step_reward: parseFloat(e.target.value) || 0 })
              }
              className="w-full px-2.5 py-1 rounded bg-secondary border border-border text-foreground font-mono text-xs focus:outline-none focus:ring-1 focus:ring-cyan-500"
            />
          </div>
          <div>
            <label htmlFor="goal_reward" className="block text-[11px] text-muted-foreground mb-1">
              Goal Reward
            </label>
            <input
              id="goal_reward"
              type="number"
              step="5"
              value={rewards.goal_reward}
              onChange={(e) =>
                setRewards({ goal_reward: parseFloat(e.target.value) || 0 })
              }
              className="w-full px-2.5 py-1 rounded bg-secondary border border-border text-amber-400 font-mono text-xs focus:outline-none focus:ring-1 focus:ring-cyan-500 font-semibold"
            />
          </div>
          <div>
            <label htmlFor="collision_penalty" className="block text-[11px] text-muted-foreground mb-1">
              Collision
            </label>
            <input
              id="collision_penalty"
              type="number"
              step="1"
              value={rewards.collision_penalty}
              onChange={(e) =>
                setRewards({ collision_penalty: parseFloat(e.target.value) || 0 })
              }
              className="w-full px-2.5 py-1 rounded bg-secondary border border-border text-rose-400 font-mono text-xs focus:outline-none focus:ring-1 focus:ring-cyan-500"
            />
          </div>
        </div>
      </div>

      {/* Persistence and Action Buttons */}
      <div className="pt-4 border-t border-border/60 space-y-2.5">
        {saveMessage && (
          <div className="p-2 rounded bg-cyan-500/10 border border-cyan-500/20 text-cyan-300 text-xs text-center font-medium">
            {saveMessage}
          </div>
        )}

        <button
          onClick={handleSave}
          disabled={saving || !validationResult.is_valid || !isProbValid}
          className="w-full flex items-center justify-center gap-2 px-4 py-2.5 rounded-lg bg-cyan-500 hover:bg-cyan-400 text-slate-950 font-semibold text-xs transition-colors shadow-lg shadow-cyan-500/20 disabled:opacity-40 disabled:cursor-not-allowed"
        >
          <Save className="h-4 w-4" />
          <span>{saving ? "Saving to MySQL..." : mazeId ? "Update Saved Maze" : "Save Maze to MySQL"}</span>
        </button>

        <button
          onClick={handleSendToSimulation}
          className="w-full flex items-center justify-center gap-2 px-4 py-2 rounded-lg bg-primary/10 hover:bg-primary/20 border border-cyan-500/30 text-cyan-300 font-medium text-xs transition-colors"
        >
          <Play className="h-3.5 w-3.5 text-cyan-400" />
          <span>Simulate in Laboratory</span>
        </button>

        <div className="grid grid-cols-2 gap-2 pt-1">
          <button
            onClick={handleExportJson}
            className="flex items-center justify-center gap-1.5 px-3 py-1.5 rounded-md border border-border bg-secondary hover:bg-muted text-muted-foreground hover:text-foreground text-xs font-medium transition-colors"
          >
            <Download className="h-3.5 w-3.5" />
            <span>Export JSON</span>
          </button>
          <button
            onClick={() => fileInputRef.current?.click()}
            className="flex items-center justify-center gap-1.5 px-3 py-1.5 rounded-md border border-border bg-secondary hover:bg-muted text-muted-foreground hover:text-foreground text-xs font-medium transition-colors"
          >
            <Upload className="h-3.5 w-3.5" />
            <span>Import JSON</span>
          </button>
          <input
            type="file"
            ref={fileInputRef}
            onChange={handleImportJson}
            accept=".json"
            className="hidden"
          />
        </div>
      </div>
    </div>
  );
};

