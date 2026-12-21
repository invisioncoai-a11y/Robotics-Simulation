import {
  Maze,
  AlgorithmMetadata,
  Experiment,
  ExperimentStats,
  ComparisonResponse,
  CellCoordinate,
} from "../types";

const BASE_URL = import.meta.env.VITE_API_BASE_URL || "/api/v1";

async function request<T>(endpoint: string, options?: RequestInit): Promise<T> {
  const url = `${BASE_URL}${endpoint}`;
  const response = await fetch(url, {
    headers: {
      "Content-Type": "application/json",
      ...options?.headers,
    },
    ...options,
  });

  if (!response.ok) {
    let errorDetail = `Request failed: ${response.statusText}`;
    try {
      const errorJson = await response.json();
      errorDetail = errorJson.detail?.message || errorJson.detail || errorDetail;
    } catch {
      // Keep default error text
    }
    throw new Error(errorDetail);
  }

  if (response.status === 204) {
    return {} as T;
  }

  return response.json();
}

export const api = {
  // Health
  getHealth: () => request<{ status: string; database: string; version: string }>("/health"),

  // Mazes
  getMazes: () => request<Maze[]>("/mazes"),
  getMaze: (id: number) => request<Maze>(`/mazes/${id}`),
  createMaze: (maze: Omit<Maze, "id" | "created_at" | "updated_at">) =>
    request<Maze>("/mazes", {
      method: "POST",
      body: JSON.stringify(maze),
    }),
  updateMaze: (id: number, maze: Partial<Maze>) =>
    request<Maze>(`/mazes/${id}`, {
      method: "PUT",
      body: JSON.stringify(maze),
    }),
  deleteMaze: (id: number) =>
    request<void>(`/mazes/${id}`, {
      method: "DELETE",
    }),
  validateMaze: (data: {
    rows: number;
    columns: number;
    start_position: CellCoordinate;
    goal_position: CellCoordinate;
    obstacles: CellCoordinate[];
  }) =>
    request<{
      is_valid: boolean;
      errors: string[];
      is_reachable: boolean;
      shortest_path_length: number | null;
      reachable_cells_count: number;
      total_cells: number;
      obstacle_count: number;
    }>("/mazes/validate", {
      method: "POST",
      body: JSON.stringify(data),
    }),
  generateMaze: (data: {
    preset: string;
    rows: number;
    columns: number;
    seed?: number;
    guarantee_reachable?: boolean;
  }) =>
    request<Maze>("/mazes/generate", {
      method: "POST",
      body: JSON.stringify(data),
    }),

  // Algorithms
  getAlgorithms: () =>
    request<{ count: number; algorithms: AlgorithmMetadata[] }>("/algorithms"),

  // Experiments
  getExperimentStats: () => request<ExperimentStats>("/experiments/stats"),
  getExperiments: (limit = 100, skip = 0) =>
    request<Experiment[]>(`/experiments?skip=${skip}&limit=${limit}`),
  getExperimentsPaginated: async (params?: {
    skip?: number;
    limit?: number;
    status?: string;
  }): Promise<{ items: Experiment[]; total: number }> => {
    const query = new URLSearchParams();
    query.set("skip", String(params?.skip ?? 0));
    query.set("limit", String(params?.limit ?? 15));
    if (params?.status && params.status !== "all") {
      query.set("status", params.status);
    }
    const url = `${BASE_URL}/experiments?${query.toString()}`;
    const response = await fetch(url, {
      headers: { "Content-Type": "application/json" },
    });
    if (!response.ok) {
      throw new Error(`Request failed: ${response.statusText}`);
    }
    const totalHeader = response.headers.get("X-Total-Count");
    const items: Experiment[] = await response.json();
    const total = totalHeader ? parseInt(totalHeader, 10) : items.length;
    return { items, total };
  },
  getExperiment: (id: number) => request<Experiment>(`/experiments/${id}`),
  createExperiment: (data: {
    name: string;
    maze_id?: number;
    maze_definition?: Maze;
    algorithms: Array<{ algorithm_id: string; parameters: Record<string, any> }>;
    random_seeds?: number[];
    evaluation_episodes?: number;
  }) =>
    request<Experiment>("/experiments", {
      method: "POST",
      body: JSON.stringify(data),
    }),
  cancelExperiment: (id: number) =>
    request<{ message: string }>(`/experiments/${id}/cancel`, {
      method: "POST",
    }),
  getExperimentResults: (id: number) =>
    request<ComparisonResponse>(`/experiments/${id}/results`),
  getExperimentTraces: (id: number) =>
    request<Record<string, any>>(`/experiments/${id}/traces`),
  getExportUrl: (id: number, format: "json" | "csv") =>
    `${BASE_URL}/experiments/${id}/export?format=${format}`,
};

