import React from "react";
import { useParams, useSearchParams, Link } from "react-router-dom";
import { ArrowLeft, RefreshCw, AlertCircle, Layers } from "lucide-react";
import { ComparisonDashboard } from "../features/comparison/ComparisonDashboard";
import { api } from "../services/api";
import { Experiment, ComparisonResponse } from "../types";

export const ComparisonPage: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const [searchParams] = useSearchParams();
  const experimentId = id ? parseInt(id, 10) : 0;
  const pairedIdParam = searchParams.get("paired_id");
  const pairedId = pairedIdParam ? parseInt(pairedIdParam, 10) : null;

  const [experiment, setExperiment] = React.useState<Experiment | null>(null);
  const [comparison, setComparison] = React.useState<ComparisonResponse | null>(null);
  const [loading, setLoading] = React.useState(true);
  const [error, setError] = React.useState<string | null>(null);

  const fetchData = React.useCallback(async (isPoll = false) => {
    if (!experimentId) return;
    if (!isPoll) setLoading(true);
    try {
      const [exp, comp] = await Promise.all([
        api.getExperiment(experimentId),
        api.getExperimentResults(experimentId),
      ]);
      setExperiment(exp);
      setComparison(comp);
      setError(null);
    } catch (err: any) {
      setError(err.message || "Failed to load experiment comparison data");
    } finally {
      setLoading(false);
    }
  }, [experimentId]);

  React.useEffect(() => {
    fetchData(false);
  }, [fetchData]);

  // Poll reliably while queued or running; stop on terminal states and cleanup on unmount
  React.useEffect(() => {
    if (!experiment) return;
    const isActive = experiment.status === "queued" || experiment.status === "running";
    if (!isActive) return;

    const timer = setInterval(() => {
      fetchData(true);
    }, 1000);

    return () => clearInterval(timer);
  }, [experiment?.status, fetchData]);

  if (loading) {
    return (
      <div className="flex flex-col items-center justify-center py-24 space-y-3">
        <RefreshCw className="h-8 w-8 text-cyan-400 animate-spin" />
        <span className="text-sm font-mono text-muted-foreground">
          Fetching multi-algorithm comparison data from MySQL...
        </span>
      </div>
    );
  }

  if (error || !experiment || !comparison) {
    return (
      <div className="p-8 rounded-xl bg-card border border-rose-500/20 text-center space-y-4 max-w-lg mx-auto my-12">
        <AlertCircle className="h-10 w-10 text-rose-400 mx-auto" />
        <h2 className="text-base font-bold text-foreground">Failed to Load Experiment</h2>
        <p className="text-xs text-muted-foreground">{error}</p>
        <Link
          to="/experiments"
          className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-secondary text-xs font-medium text-foreground hover:bg-muted"
        >
          <ArrowLeft className="h-3.5 w-3.5" />
          <span>Back to Experiments History</span>
        </Link>
      </div>
    );
  }

  const isInProgress = experiment.status === "queued" || experiment.status === "running";

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <Link
          to="/experiments"
          className="inline-flex items-center gap-1.5 text-xs text-muted-foreground hover:text-cyan-400 transition-colors font-medium"
        >
          <ArrowLeft className="h-3.5 w-3.5" />
          <span>Back to Experiments</span>
        </Link>

        {pairedId && (
          <Link
            to={`/compare/${pairedId}?paired_id=${experiment.id}`}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-amber-500/15 hover:bg-amber-500/25 border border-amber-500/30 text-amber-300 text-xs font-semibold transition-colors"
          >
            <Layers className="h-3.5 w-3.5" />
            <span>Switch to Paired Experiment #{pairedId}</span>
          </Link>
        )}
      </div>

      {isInProgress && (
        <div
          data-testid="experiment-running-banner"
          className="p-4 rounded-xl bg-cyan-500/10 border border-cyan-500/30 space-y-2"
        >
          <div className="flex items-center justify-between text-xs">
            <div className="flex items-center gap-2 text-cyan-300 font-semibold">
              <RefreshCw className="h-4 w-4 animate-spin" />
              <span>
                Experiment #{experiment.id} is {experiment.status.toUpperCase()} — automatically refreshing results...
              </span>
            </div>
            <span className="font-mono text-cyan-400">
              {experiment.runs.filter((r) => r.status === "completed").length} / {experiment.runs.length} runs
            </span>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-2">
            {experiment.runs.map((r) => (
              <div key={r.id} className="p-2 rounded bg-card/70 border border-border text-[11px] font-mono">
                <div className="flex justify-between mb-1">
                  <span>{r.algorithm_identifier}</span>
                  <span className="text-cyan-400">{Math.round(r.progress)}%</span>
                </div>
                <div className="h-1.5 w-full rounded bg-secondary overflow-hidden">
                  <div
                    className="h-full bg-cyan-500 transition-all"
                    style={{ width: `${Math.min(100, Math.round(r.progress))}%` }}
                  />
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {(experiment.status === "failed" || experiment.status === "cancelled") && (
        <div className="p-4 rounded-xl bg-rose-500/10 border border-rose-500/30 text-rose-300 text-xs flex items-center gap-2">
          <AlertCircle className="h-4 w-4 shrink-0" />
          <span>
            Experiment {experiment.status}
            {experiment.error_message ? `: ${experiment.error_message}` : "."}
          </span>
        </div>
      )}

      <ComparisonDashboard experiment={experiment} comparison={comparison} />
    </div>
  );
};

