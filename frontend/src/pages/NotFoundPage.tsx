import React from "react";
import { Link } from "react-router-dom";
import { Compass, ArrowLeft } from "lucide-react";

export const NotFoundPage: React.FC = () => {
  return (
    <div className="flex flex-col items-center justify-center min-h-[60vh] text-center px-4">
      <div className="h-16 w-16 rounded-2xl bg-cyan-500/10 border border-cyan-500/20 flex items-center justify-center mb-6 text-cyan-400">
        <Compass className="h-8 w-8 animate-pulse" />
      </div>
      <h1 className="text-4xl font-extrabold text-foreground mb-2">404</h1>
      <h2 className="text-xl font-bold text-foreground mb-3">Page Not Found</h2>
      <p className="text-sm text-muted-foreground max-w-md mb-8">
        The navigation coordinates you requested do not map to an existing simulation laboratory page.
      </p>
      <Link
        to="/"
        className="inline-flex items-center gap-2 px-5 py-2.5 rounded-lg bg-cyan-500 hover:bg-cyan-400 text-slate-950 font-bold text-xs transition-colors shadow-lg shadow-cyan-500/20"
      >
        <ArrowLeft className="h-4 w-4" />
        Return to Dashboard
      </Link>
    </div>
  );
};

