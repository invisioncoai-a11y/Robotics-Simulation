import React from "react";
import { Check, Settings, ChevronDown, ChevronUp } from "lucide-react";
import { AlgorithmMetadata } from "../../types";

interface AlgorithmSelectorCardProps {
  metadata: AlgorithmMetadata;
  selected: boolean;
  onToggle: () => void;
  config: Record<string, any>;
  onConfigChange: (newConfig: Record<string, any>) => void;
}

export const AlgorithmSelectorCard: React.FC<AlgorithmSelectorCardProps> = ({
  metadata,
  selected,
  onToggle,
  config,
  onConfigChange,
}) => {
  const [showConfig, setShowConfig] = React.useState(false);

  const isPlanning = metadata.type === "model_based";

  return (
    <div
      className={`rounded-xl border transition-all ${
        selected
          ? "border-cyan-500 bg-cyan-950/20 shadow-lg shadow-cyan-500/10 ring-1 ring-cyan-500/50"
          : "border-border bg-card/60 hover:border-slate-700"
      }`}
    >
      <div className="p-4 flex items-start justify-between gap-3">
        <div
          onClick={onToggle}
          className="flex items-start gap-3 cursor-pointer flex-1 select-none"
        >
          <div
            className={`mt-0.5 h-5 w-5 rounded flex items-center justify-center border transition-colors ${
              selected
                ? "bg-cyan-500 border-cyan-500 text-slate-950"
                : "border-slate-600 bg-secondary"
            }`}
          >
            {selected && <Check className="h-3.5 w-3.5 stroke-[3]" />}
          </div>

          <div>
            <div className="flex items-center gap-2 mb-1">
              <h4 className="text-sm font-bold text-foreground">{metadata.name}</h4>
              <span
                className={`text-[10px] font-mono px-2 py-0.5 rounded font-semibold ${
                  isPlanning
                    ? "bg-indigo-500/15 text-indigo-400 border border-indigo-500/20"
                    : "bg-cyan-500/15 text-cyan-400 border border-cyan-500/20"
                }`}
              >
                {isPlanning ? "Dynamic Programming" : "Model-Free RL"}
              </span>
            </div>
            <p className="text-xs text-muted-foreground line-clamp-2 leading-relaxed">
              {metadata.description}
            </p>
          </div>
        </div>

        <button
          onClick={() => setShowConfig(!showConfig)}
          className="p-1.5 rounded-md border border-border bg-secondary/50 text-muted-foreground hover:text-foreground hover:bg-muted/40 transition-colors"
          title="Configure Parameters"
        >
          {showConfig ? <ChevronUp className="h-4 w-4" /> : <Settings className="h-4 w-4" />}
        </button>
      </div>

      {/* Expandable Parameter Form */}
      {showConfig && (
        <div className="px-4 pb-4 pt-2 border-t border-border/60 bg-secondary/20 rounded-b-xl space-y-3">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold text-muted-foreground uppercase font-mono">
              Hyperparameters
            </span>
            <button
              onClick={() => onConfigChange({ ...metadata.default_parameters })}
              className="text-[11px] text-cyan-400 hover:underline"
            >
              Reset to Defaults
            </button>
          </div>

          <div className="grid grid-cols-2 sm:grid-cols-3 gap-3 text-xs">
            {/* Gamma is common to all */}
            <div>
              <label className="block text-[11px] text-muted-foreground mb-1">
                Gamma (γ)
              </label>
              <input
                type="number"
                step="0.01"
                min="0.1"
                max="0.999"
                value={config.gamma ?? 0.95}
                onChange={(e) =>
                  onConfigChange({ ...config, gamma: parseFloat(e.target.value) })
                }
                className="w-full px-2.5 py-1 rounded bg-secondary border border-border text-foreground font-mono text-xs focus:outline-none focus:ring-1 focus:ring-cyan-500"
              />
            </div>

            {/* Value Iteration specific */}
            {metadata.id === "value_iteration" && (
              <>
                <div>
                  <label className="block text-[11px] text-muted-foreground mb-1">
                    Threshold (θ)
                  </label>
                  <input
                    type="number"
                    step="0.0001"
                    value={config.theta ?? 0.0001}
                    onChange={(e) =>
                      onConfigChange({ ...config, theta: parseFloat(e.target.value) })
                    }
                    className="w-full px-2.5 py-1 rounded bg-secondary border border-border text-foreground font-mono text-xs focus:outline-none focus:ring-1 focus:ring-cyan-500"
                  />
                </div>
                <div>
                  <label className="block text-[11px] text-muted-foreground mb-1">
                    Max Iterations
                  </label>
                  <input
                    type="number"
                    step="50"
                    value={config.max_iterations ?? 1000}
                    onChange={(e) =>
                      onConfigChange({ ...config, max_iterations: parseInt(e.target.value) })
                    }
                    className="w-full px-2.5 py-1 rounded bg-secondary border border-border text-foreground font-mono text-xs focus:outline-none focus:ring-1 focus:ring-cyan-500"
                  />
                </div>
              </>
            )}

            {/* Policy Iteration specific */}
            {metadata.id === "policy_iteration" && (
              <>
                <div>
                  <label className="block text-[11px] text-muted-foreground mb-1">
                    Eval Threshold (θ)
                  </label>
                  <input
                    type="number"
                    step="0.0001"
                    value={config.theta_eval ?? 0.0001}
                    onChange={(e) =>
                      onConfigChange({ ...config, theta_eval: parseFloat(e.target.value) })
                    }
                    className="w-full px-2.5 py-1 rounded bg-secondary border border-border text-foreground font-mono text-xs focus:outline-none focus:ring-1 focus:ring-cyan-500"
                  />
                </div>
                <div>
                  <label className="block text-[11px] text-muted-foreground mb-1">
                    Max Policy Iterations
                  </label>
                  <input
                    type="number"
                    step="10"
                    value={config.max_policy_iterations ?? 100}
                    onChange={(e) =>
                      onConfigChange({ ...config, max_policy_iterations: parseInt(e.target.value) })
                    }
                    className="w-full px-2.5 py-1 rounded bg-secondary border border-border text-foreground font-mono text-xs focus:outline-none focus:ring-1 focus:ring-cyan-500"
                  />
                </div>
              </>
            )}

            {/* Reinforcement Learning parameters */}
            {["q_learning", "sarsa", "dyna_q", "monte_carlo"].includes(metadata.id) && (
              <>
                <div>
                  <label className="block text-[11px] text-muted-foreground mb-1">
                    Alpha (α)
                  </label>
                  <input
                    type="number"
                    step="0.05"
                    min="0.01"
                    max="1.0"
                    value={config.alpha ?? 0.1}
                    onChange={(e) =>
                      onConfigChange({ ...config, alpha: parseFloat(e.target.value) })
                    }
                    className="w-full px-2.5 py-1 rounded bg-secondary border border-border text-foreground font-mono text-xs focus:outline-none focus:ring-1 focus:ring-cyan-500"
                  />
                </div>
                <div>
                  <label className="block text-[11px] text-muted-foreground mb-1">
                    Epsilon (ε)
                  </label>
                  <input
                    type="number"
                    step="0.05"
                    min="0.0"
                    max="1.0"
                    value={config.epsilon ?? 0.3}
                    onChange={(e) =>
                      onConfigChange({ ...config, epsilon: parseFloat(e.target.value) })
                    }
                    className="w-full px-2.5 py-1 rounded bg-secondary border border-border text-foreground font-mono text-xs focus:outline-none focus:ring-1 focus:ring-cyan-500"
                  />
                </div>
                <div>
                  <label className="block text-[11px] text-muted-foreground mb-1">
                    Episodes
                  </label>
                  <input
                    type="number"
                    step="50"
                    min="50"
                    max="2000"
                    value={config.episodes ?? 400}
                    onChange={(e) =>
                      onConfigChange({ ...config, episodes: parseInt(e.target.value) })
                    }
                    className="w-full px-2.5 py-1 rounded bg-secondary border border-border text-foreground font-mono text-xs focus:outline-none focus:ring-1 focus:ring-cyan-500"
                  />
                </div>
                {metadata.id === "dyna_q" && (
                  <div>
                    <label className="block text-[11px] text-muted-foreground mb-1">
                      Planning Steps (k)
                    </label>
                    <input
                      type="number"
                      step="1"
                      min="1"
                      max="20"
                      value={config.planning_steps ?? 5}
                      onChange={(e) =>
                        onConfigChange({ ...config, planning_steps: parseInt(e.target.value) })
                      }
                      className="w-full px-2.5 py-1 rounded bg-secondary border border-border text-foreground font-mono text-xs focus:outline-none focus:ring-1 focus:ring-cyan-500"
                    />
                  </div>
                )}
                <div>
                  <label className="block text-[11px] text-muted-foreground mb-1">
                    Epsilon Schedule
                  </label>
                  <select
                    value={config.is_decaying ? "decay" : "constant"}
                    onChange={(e) =>
                      onConfigChange({ ...config, is_decaying: e.target.value === "decay" })
                    }
                    className="w-full px-2 py-1 rounded bg-secondary border border-border text-foreground text-xs focus:outline-none focus:ring-1 focus:ring-cyan-500"
                  >
                    <option value="decay">Decaying (×0.995)</option>
                    <option value="constant">Constant</option>
                  </select>
                </div>
              </>
            )}
          </div>
        </div>
      )}
    </div>
  );
};

