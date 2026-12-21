export type CellCoordinate = [number, number];

export interface MovementDynamics {
  intended_prob: number;
  slip_left_prob: number;
  slip_right_prob: number;
}

export interface RewardsConfig {
  step_reward: number;
  goal_reward: number;
  collision_penalty: number;
}

export interface Maze {
  id?: number;
  name: string;
  description?: string;
  rows: number;
  columns: number;
  start_position: CellCoordinate;
  goal_position: CellCoordinate;
  obstacles: CellCoordinate[];
  movement_dynamics: MovementDynamics;
  rewards: RewardsConfig;
  created_at?: string;
  updated_at?: string;
}

export interface AlgorithmMetadata {
  id: string;
  name: string;
  category: string;
  type: string;
  description: string;
  default_parameters: Record<string, any>;
}

export interface TrajectoryStep {
  step: number;
  state: CellCoordinate;
  action: number;
  next_state: CellCoordinate;
  reward: number;
  collision: boolean;
  done: boolean;
}

export interface EvaluationResult {
  success_rate: number;
  average_path_length: number;
  average_cumulative_reward: number;
  collision_rate: number; // Percentage in [0, 100]
  evaluation_episodes: number;
  sample_trajectory?: TrajectoryStep[];
  result_statistics?: {
    multi_seed?: boolean;
    seeds?: number[];
    num_seeds?: number;
    representative_seed?: number;
    std_reward?: number;
    min_reward?: number;
    max_reward?: number;
    evaluation_duration?: number;
    seed_runs?: Array<{
      seed: number;
      success_rate: number;
      average_path_length: number;
      average_cumulative_reward: number;
      collision_rate: number;
      duration: number;
    }>;
  };
}

export interface TrainingHistoryPoint {
  episode: number;
  seed?: number | null;
  cumulative_reward: number;
  steps: number;
  collisions: number;
  success: boolean;
  epsilon?: number;
  num_seeds?: number;
}

export interface DiagnosticSnapshot {
  iteration: number;
  delta?: number | null;
  values?: Record<string, number>;
  policy?: Record<string, number>;
  eval_sweeps?: number;
  policy_changes?: number | null;
  is_final?: boolean;
}

export interface SeedArtifact {
  seed: number;
  policy?: Record<string, number>;
  value_table?: Record<string, number>;
  q_table?: Record<string, Record<string, number>>;
  diagnostic_summary?: Record<string, any>;
  sample_trajectory?: TrajectoryStep[];
  training_history?: TrainingHistoryPoint[];
  evaluation_metrics?: Record<string, any>;
}

export interface AlgorithmRun {
  id: number;
  experiment_id: number;
  algorithm_identifier: string;
  algorithm_configuration: Record<string, any>;
  status: "queued" | "running" | "completed" | "failed" | "cancelled";
  progress: number;
  planning_or_training_duration: number;
  diagnostic_summary?: Record<string, any>;
  policy?: Record<string, number>;
  value_table?: Record<string, number>;
  q_table?: Record<string, Record<string, number>>;
  seed_artifacts?: Record<string, SeedArtifact>;
  training_history?: TrainingHistoryPoint[];
  evaluation_result?: EvaluationResult;
  created_at: string;
  completed_at?: string;
}

export interface Experiment {
  id: number;
  name: string;
  maze_id?: number;
  maze_snapshot: Maze;
  configuration: Record<string, any>;
  random_seeds: number[];
  status: "queued" | "running" | "completed" | "failed" | "cancelled";
  created_at: string;
  started_at?: string;
  finished_at?: string;
  error_message?: string;
  runs: AlgorithmRun[];
}

export interface ExperimentStats {
  total: number;
  completed: number;
  running: number;
  queued: number;
  failed: number;
  cancelled: number;
}

export interface MetricComparisonItem {
  algorithm_identifier: string;
  run_id: number;
  algorithm_name: string;
  category: string;
  success_rate: number;
  average_path_length: number;
  average_cumulative_reward: number;
  collision_rate: number;
  execution_duration: number;
  evaluation_duration: number;
}

export interface ConvergenceMeta {
  algorithm: string;
  converged: boolean;
  threshold?: number | null;
  iterations?: number;
  final_delta?: number | null;
}

export interface ComparisonResponse {
  experiment_id: number;
  experiment_name: string;
  maze_name: string;
  status: string;
  random_seeds?: number[];
  metrics_table: MetricComparisonItem[];
  insights: string[];
  training_curves: Record<string, TrainingHistoryPoint[]>;
  convergence_data: Record<string, Array<{ iteration: number; delta: number; policy_changes?: number }>>;
  convergence_meta?: Record<string, ConvergenceMeta>;
}

