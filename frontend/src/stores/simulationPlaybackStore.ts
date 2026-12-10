import { create } from "zustand";
import { TrajectoryStep } from "../types";

interface SimulationPlaybackState {
  currentStepIndex: number;
  isPlaying: boolean;
  playbackSpeed: number; // 0.5, 1, 2, 4
  showPath: boolean;
  showPolicy: boolean;
  showValues: boolean;
  showVisited: boolean;

  // Active run trajectory
  trajectory: TrajectoryStep[];

  // Actions
  setTrajectory: (trajectory: TrajectoryStep[]) => void;
  setCurrentStepIndex: (index: number) => void;
  setIsPlaying: (playing: boolean) => void;
  togglePlay: () => void;
  setPlaybackSpeed: (speed: number) => void;
  toggleShowPath: () => void;
  toggleShowPolicy: () => void;
  toggleShowValues: () => void;
  toggleShowVisited: () => void;

  stepForward: () => void;
  stepBackward: () => void;
  restart: () => void;
}

export const useSimulationPlaybackStore = create<SimulationPlaybackState>((set, get) => ({
  currentStepIndex: 0,
  isPlaying: false,
  playbackSpeed: 1,
  showPath: true,
  showPolicy: true,
  showValues: true,
  showVisited: true,
  trajectory: [],

  setTrajectory: (trajectory) =>
    set({
      trajectory,
      currentStepIndex: 0,
      isPlaying: false,
    }),

  setCurrentStepIndex: (currentStepIndex) =>
    set({
      currentStepIndex: Math.max(0, Math.min(get().trajectory.length - 1, currentStepIndex)),
    }),

  setIsPlaying: (isPlaying) => set({ isPlaying }),
  togglePlay: () => set((s) => ({ isPlaying: !s.isPlaying })),
  setPlaybackSpeed: (playbackSpeed) => set({ playbackSpeed }),

  toggleShowPath: () => set((s) => ({ showPath: !s.showPath })),
  toggleShowPolicy: () => set((s) => ({ showPolicy: !s.showPolicy })),
  toggleShowValues: () => set((s) => ({ showValues: !s.showValues })),
  toggleShowVisited: () => set((s) => ({ showVisited: !s.showVisited })),

  stepForward: () => {
    const { currentStepIndex, trajectory } = get();
    if (currentStepIndex < trajectory.length - 1) {
      set({ currentStepIndex: currentStepIndex + 1 });
    }
  },

  stepBackward: () => {
    const { currentStepIndex } = get();
    if (currentStepIndex > 0) {
      set({ currentStepIndex: currentStepIndex - 1 });
    }
  },

  restart: () => set({ currentStepIndex: 0, isPlaying: false }),
}));

