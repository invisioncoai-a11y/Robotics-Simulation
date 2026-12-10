import React from "react";
import { useParams, Link } from "react-router-dom";
import { ArrowLeft, RefreshCw, AlertCircle } from "lucide-react";
import { ComparisonDashboard } from "../features/comparison/ComparisonDashboard";
import { api } from "../services/api";
import { Experiment, ComparisonResponse } from "../types";

export const ComparisonPage: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const experimentId = id ? parseInt(id) : 0;

  const [experiment, setExperiment] = React.useState<Experiment | null>(null);
  const [comparison, setComparison] = React.useState<ComparisonResponse | null>(null);
  const [loading, setLoading] = React.useState(true);
  const [error, setError] = React.useState<string | null>(null);

  const fetchData = React.useCallback(() => {
    if (!experimentId) return;
    setLoading(true);
    Promise.all([
      api.getExperiment(experimentId),
      api.getExperimentResults(experimentId),
    ])
      .then(([exp, comp]) => {
        setExperiment(exp);
        setComparison(comp);
        setLoading(false);
      })
      .catch((err) => {
        setError(err.message || "Failed to load experiment comparison data");
        setLoading(false);
      });
  }, [experimentId]);

  React.useEffect(() => {
    fetchData();
  }, [fetchData]);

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

  return (
    <div className="space-y-6">
      <Link
        to="/experiments"
        className="inline-flex items-center gap-1.5 text-xs text-muted-foreground hover:text-cyan-400 transition-colors font-medium"
      >
        <ArrowLeft className="h-3.5 w-3.5" />
        <span>Back to Experiments</span>
      </Link>

      <ComparisonDashboard experiment={experiment} comparison={comparison} />
    </div>
  );
};

