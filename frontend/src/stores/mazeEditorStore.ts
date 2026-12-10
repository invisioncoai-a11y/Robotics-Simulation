import { create } from "zustand";
import { CellCoordinate, MovementDynamics, RewardsConfig, Maze } from "../types";

export type EditorTool = "select" | "wall" | "erase" | "start" | "goal";

interface MazeEditorState {
  name: string;
  description: string;
  rows: number;
  columns: number;
  start_position: CellCoordinate;
  goal_position: CellCoordinate;
  obstacles: CellCoordinate[];
  movement_dynamics: MovementDynamics;
  rewards: RewardsConfig;

  // Editor interaction state
  selectedTool: EditorTool;
  isMouseDown: boolean;
  hoveredCell: CellCoordinate | null;
  zoom: number;

  // Validation
  isReachable: boolean;
  shortestPathLength: number | null;
  validationErrors: string[];

  // Undo / Redo stacks
  undoStack: Array<{
    obstacles: CellCoordinate[];
    start_position: CellCoordinate;
    goal_position: CellCoordinate;
  }>;
  redoStack: Array<{
    obstacles: CellCoordinate[];
    start_position: CellCoordinate;
    goal_position: CellCoordinate;
  }>;

  // Actions
  setName: (name: string) => void;
  setDescription: (desc: string) => void;
  setDimensions: (rows: number, cols: number) => void;
  setSelectedTool: (tool: EditorTool) => void;
  setIsMouseDown: (down: boolean) => void;
  setHoveredCell: (cell: CellCoordinate | null) => void;
  setZoom: (zoom: number) => void;
  setMovementDynamics: (dynamics: Partial<MovementDynamics>) => void;
  setRewards: (rewards: Partial<RewardsConfig>) => void;
  setValidation: (reachable: boolean, pathLen: number | null, errors: string[]) => void;

  handleCellInteraction: (r: number, c: number) => void;
  loadMaze: (maze: Maze) => void;
  clearMaze: () => void;
  undo: () => void;
  redo: () => void;
}

const DEFAULT_MAZE = {
  name: "New Grid Simulation",
  description: "Custom grid-world navigation maze",
  rows: 8,
  columns: 8,
  start_position: [0, 0] as CellCoordinate,
  goal_position: [7, 7] as CellCoordinate,
  obstacles: [
    [1, 2], [2, 2], [3, 2],
    [4, 5], [5, 5], [6, 5],
    [2, 4], [3, 4],
  ] as CellCoordinate[],
  movement_dynamics: {
    intended_prob: 0.8,
    slip_left_prob: 0.1,
    slip_right_prob: 0.1,
  },
  rewards: {
    step_reward: -1.0,
    goal_reward: 100.0,
    collision_penalty: -10.0,
  },
};

export const useMazeEditorStore = create<MazeEditorState>((set, get) => ({
  ...DEFAULT_MAZE,
  selectedTool: "wall",
  isMouseDown: false,
  hoveredCell: null,
  zoom: 1,
  isReachable: true,
  shortestPathLength: 14,
  validationErrors: [],
  undoStack: [],
  redoStack: [],

  setName: (name) => set({ name }),
  setDescription: (description) => set({ description }),
  setDimensions: (rows, columns) => {
    const s = get();
    // Keep start and goal within bounds
    const start_position: CellCoordinate = [
      Math.min(s.start_position[0], rows - 1),
      Math.min(s.start_position[1], columns - 1),
    ];
    const goal_position: CellCoordinate = [
      Math.min(s.goal_position[0], rows - 1),
      Math.min(s.goal_position[1], columns - 1),
    ];
    const obstacles = s.obstacles.filter(
      ([r, c]) => r < rows && c < columns && !(r === start_position[0] && c === start_position[1]) && !(r === goal_position[0] && c === goal_position[1])
    );
    set({ rows, columns, start_position, goal_position, obstacles });
  },
  setSelectedTool: (selectedTool) => set({ selectedTool }),
  setIsMouseDown: (isMouseDown) => set({ isMouseDown }),
  setHoveredCell: (hoveredCell) => set({ hoveredCell }),
  setZoom: (zoom) => set({ zoom: Math.max(0.6, Math.min(2.0, zoom)) }),
  setMovementDynamics: (dynamics) =>
    set((state) => ({ movement_dynamics: { ...state.movement_dynamics, ...dynamics } })),
  setRewards: (rewards) =>
    set((state) => ({ rewards: { ...state.rewards, ...rewards } })),
  setValidation: (isReachable, shortestPathLength, validationErrors) =>
    set({ isReachable, shortestPathLength, validationErrors }),

  handleCellInteraction: (r, c) => {
    const state = get();
    const { selectedTool, start_position, goal_position, obstacles } = state;

    // Snapshot current state for undo
    const currentSnapshot = {
      obstacles: [...obstacles.map(([or, oc]) => [or, oc] as CellCoordinate)],
      start_position: [...start_position] as CellCoordinate,
      goal_position: [...goal_position] as CellCoordinate,
    };

    let newObstacles = [...obstacles];
    let newStart = [...start_position] as CellCoordinate;
    let newGoal = [...goal_position] as CellCoordinate;
    let changed = false;

    if (selectedTool === "start") {
      if (!(r === goal_position[0] && c === goal_position[1])) {
        newStart = [r, c];
        newObstacles = newObstacles.filter(([or, oc]) => !(or === r && oc === c));
        changed = true;
      }
    } else if (selectedTool === "goal") {
      if (!(r === start_position[0] && c === start_position[1])) {
        newGoal = [r, c];
        newObstacles = newObstacles.filter(([or, oc]) => !(or === r && oc === c));
        changed = true;
      }
    } else if (selectedTool === "wall") {
      const isStart = r === start_position[0] && c === start_position[1];
      const isGoal = r === goal_position[0] && c === goal_position[1];
      const exists = newObstacles.some(([or, oc]) => or === r && oc === c);
      if (!isStart && !isGoal && !exists) {
        newObstacles.push([r, c]);
        changed = true;
      }
    } else if (selectedTool === "erase") {
      const initialLen = newObstacles.length;
      newObstacles = newObstacles.filter(([or, oc]) => !(or === r && oc === c));
      if (newObstacles.length !== initialLen) {
        changed = true;
      }
    }

    if (changed) {
      set({
        obstacles: newObstacles,
        start_position: newStart,
        goal_position: newGoal,
        undoStack: [...state.undoStack.slice(-30), currentSnapshot],
        redoStack: [],
      });
    }
  },

  loadMaze: (maze) => {
    set({
      name: maze.name,
      description: maze.description || "",
      rows: maze.rows,
      columns: maze.columns,
      start_position: maze.start_position,
      goal_position: maze.goal_position,
      obstacles: maze.obstacles,
      movement_dynamics: maze.movement_dynamics || DEFAULT_MAZE.movement_dynamics,
      rewards: maze.rewards || DEFAULT_MAZE.rewards,
      undoStack: [],
      redoStack: [],
    });
  },

  clearMaze: () => {
    const s = get();
    set({
      obstacles: [],
      undoStack: [
        ...s.undoStack.slice(-30),
        {
          obstacles: [...s.obstacles],
          start_position: [...s.start_position],
          goal_position: [...s.goal_position],
        },
      ],
      redoStack: [],
    });
  },

  undo: () => {
    const { undoStack, redoStack, obstacles, start_position, goal_position } = get();
    if (undoStack.length === 0) return;

    const previous = undoStack[undoStack.length - 1];
    const newUndo = undoStack.slice(0, -1);
    const current = { obstacles, start_position, goal_position };

    set({
      obstacles: previous.obstacles,
      start_position: previous.start_position,
      goal_position: previous.goal_position,
      undoStack: newUndo,
      redoStack: [...redoStack, current],
    });
  },

  redo: () => {
    const { undoStack, redoStack, obstacles, start_position, goal_position } = get();
    if (redoStack.length === 0) return;

    const next = redoStack[redoStack.length - 1];
    const newRedo = redoStack.slice(0, -1);
    const current = { obstacles, start_position, goal_position };

    set({
      obstacles: next.obstacles,
      start_position: next.start_position,
      goal_position: next.goal_position,
      undoStack: [...undoStack, current],
      redoStack: newRedo,
    });
  },
}));
