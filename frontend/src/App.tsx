import React from "react";
import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { AppLayout } from "./components/layout/AppLayout";
import { DashboardPage } from "./pages/DashboardPage";
import { MazesLibraryPage } from "./pages/MazesLibraryPage";
import { MazeBuilderPage } from "./pages/MazeBuilderPage";
import { SimulationLabPage } from "./pages/SimulationLabPage";
import { ExperimentsHistoryPage } from "./pages/ExperimentsHistoryPage";
import { ComparisonPage } from "./pages/ComparisonPage";
import { LearnPage } from "./pages/LearnPage";
import { NotFoundPage } from "./pages/NotFoundPage";

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      refetchOnWindowFocus: false,
      staleTime: 5000,
    },
  },
});

export const App: React.FC = () => {
  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter future={{ v7_startTransition: true, v7_relativeSplatPath: true }}>
        <Routes>
          <Route path="/" element={<AppLayout />}>
            <Route index element={<DashboardPage />} />
            <Route path="mazes" element={<MazesLibraryPage />} />
            <Route path="mazes/new" element={<MazeBuilderPage />} />
            <Route path="mazes/:id/edit" element={<MazeBuilderPage />} />
            <Route path="simulation" element={<SimulationLabPage />} />
            <Route path="experiments" element={<ExperimentsHistoryPage />} />
            <Route path="experiments/:id" element={<ComparisonPage />} />
            <Route path="compare/:id" element={<ComparisonPage />} />
            <Route path="learn" element={<LearnPage />} />
            <Route path="*" element={<NotFoundPage />} />
          </Route>
        </Routes>
      </BrowserRouter>
    </QueryClientProvider>
  );
};

export default App;

