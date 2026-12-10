import React from "react";
import { Link } from "react-router-dom";
import { Terminal, Award, BookOpen } from "lucide-react";

export const Footer: React.FC = () => {
  return (
    <footer className="border-t border-border bg-card/40 mt-auto py-8">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 flex flex-col md:flex-row items-center justify-between gap-4 text-xs text-muted-foreground">
        <div className="flex items-center gap-2">
          <Terminal className="h-4 w-4 text-cyan-400" />
          <span>
            Course: <strong className="text-foreground">AI630 Robotics and Planning</strong> — Autonomous Simulation Platform
          </span>
        </div>

        <div className="flex items-center gap-6">
          <Link to="/learn" className="hover:text-cyan-400 transition-colors flex items-center gap-1.5">
            <BookOpen className="h-3.5 w-3.5" />
            <span>Algorithm Theory</span>
          </Link>
          <div className="flex items-center gap-1.5">
            <Award className="h-3.5 w-3.5 text-indigo-400" />
            <span>VI • PI • Q-Learning • SARSA</span>
          </div>
        </div>

        <div className="text-right">
          <span>Simulation Engine &copy; {new Date().getFullYear()}</span>
        </div>
      </div>
    </footer>
  );
};

