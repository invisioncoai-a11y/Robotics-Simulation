import React from "react";
import { Link, useLocation } from "react-router-dom";
import {
  Compass,
  Grid,
  PlaySquare,
  BarChart3,
  BookOpen,
  Sun,
  Moon,
  Database,
  Layers,
  Menu,
  X,
} from "lucide-react";
import { useUiPreferencesStore } from "../../stores/uiPreferencesStore";
import { api } from "../../services/api";

export const Navbar: React.FC = () => {
  const location = useLocation();
  const { theme, toggleTheme } = useUiPreferencesStore();
  const [dbStatus, setDbStatus] = React.useState<"connected" | "disconnected" | "checking">("checking");
  const [mobileMenuOpen, setMobileMenuOpen] = React.useState(false);

  // Close mobile menu on route change
  React.useEffect(() => {
    setMobileMenuOpen(false);
  }, [location.pathname]);

  React.useEffect(() => {
    let mounted = true;
    api.getHealth()
      .then((data) => {
        if (mounted) {
          setDbStatus(data.database === "connected" ? "connected" : "disconnected");
        }
      })
      .catch(() => {
        if (mounted) setDbStatus("disconnected");
      });
    return () => {
      mounted = false;
    };
  }, []);

  const navLinks = [
    { to: "/", label: "Dashboard", icon: Compass },
    { to: "/mazes", label: "Mazes", icon: Grid },
    { to: "/mazes/new", label: "Builder", icon: Layers },
    { to: "/simulation", label: "Simulation", icon: PlaySquare },
    { to: "/experiments", label: "Experiments", icon: BarChart3 },
    { to: "/learn", label: "Learn", icon: BookOpen },
  ];

  return (
    <header className="sticky top-0 z-50 border-b border-border bg-card/80 backdrop-blur-md">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
        {/* Brand identity */}
        <Link to="/" className="flex items-center gap-3 group">
          <div className="h-10 w-10 rounded-lg bg-gradient-to-tr from-cyan-600 to-indigo-600 flex items-center justify-center shadow-lg shadow-cyan-500/20 group-hover:scale-105 transition-transform">
            <Compass className="h-6 w-6 text-white" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <span className="font-bold text-base sm:text-lg tracking-tight text-foreground">
                Robot Navigation Lab
              </span>
              <span className="text-[10px] uppercase font-mono px-1.5 py-0.5 rounded bg-cyan-500/10 text-cyan-400 border border-cyan-500/20 font-semibold">
                AI630
              </span>
            </div>
            <p className="text-xs text-muted-foreground hidden sm:block">
              Intelligent Autonomous Navigation &amp; RL
            </p>
          </div>
        </Link>

        {/* Navigation links */}
        <nav className="hidden md:flex items-center gap-1">
          {navLinks.map(({ to, label, icon: Icon }) => {
            const isActive = location.pathname === to || (to !== "/" && location.pathname.startsWith(to));
            return (
              <Link
                key={to}
                to={to}
                className={`flex items-center gap-2 px-3 py-1.5 rounded-md text-sm font-medium transition-colors ${
                  isActive
                    ? "bg-primary/10 text-cyan-400 border border-cyan-500/20"
                    : "text-muted-foreground hover:text-foreground hover:bg-muted/50"
                }`}
              >
                <Icon className="h-4 w-4" />
                {label}
              </Link>
            );
          })}
        </nav>

        {/* Right side status & theme toggle */}
        <div className="flex items-center gap-3">
          <div
            className="flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-mono border border-border bg-secondary/50"
            title={`Database status: ${dbStatus}`}
          >
            <Database className="h-3.5 w-3.5 text-muted-foreground" />
            <span
              className={`h-2 w-2 rounded-full ${
                dbStatus === "connected"
                  ? "bg-emerald-500 animate-pulse"
                  : dbStatus === "checking"
                  ? "bg-amber-500"
                  : "bg-rose-500"
              }`}
            />
            <span className="hidden sm:inline capitalize text-muted-foreground text-[11px]">
              MySQL {dbStatus}
            </span>
          </div>

          <button
            onClick={toggleTheme}
            className="p-2 rounded-md text-muted-foreground hover:text-foreground hover:bg-muted/50 transition-colors"
            title="Toggle theme"
          >
            {theme === "dark" ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
          </button>

          {/* Mobile hamburger menu toggle */}
          <button
            onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
            className="md:hidden p-2 rounded-md text-muted-foreground hover:text-foreground hover:bg-muted/50 transition-colors"
            title="Toggle navigation menu"
            aria-label="Toggle navigation menu"
          >
            {mobileMenuOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
          </button>
        </div>
      </div>

      {/* Mobile navigation drawer / dropdown */}
      {mobileMenuOpen && (
        <div className="md:hidden border-t border-border bg-card/95 backdrop-blur-md px-4 py-3 space-y-1">
          {navLinks.map(({ to, label, icon: Icon }) => {
            const isActive = location.pathname === to || (to !== "/" && location.pathname.startsWith(to));
            return (
              <Link
                key={to}
                to={to}
                onClick={() => setMobileMenuOpen(false)}
                className={`flex items-center gap-3 px-3 py-2 rounded-lg text-sm font-medium transition-colors ${
                  isActive
                    ? "bg-primary/10 text-cyan-400 border border-cyan-500/20 font-semibold"
                    : "text-muted-foreground hover:text-foreground hover:bg-muted/50"
                }`}
              >
                <Icon className="h-4 w-4" />
                {label}
              </Link>
            );
          })}
        </div>
      )}
    </header>
  );
};

