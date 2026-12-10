import React from "react";
import {
  BookOpen,
  Brain,
  Compass,
  Zap,
  Sliders,
  Sparkles,
  GitBranch,
  Layers,
} from "lucide-react";

export const LearnPage: React.FC = () => {
  return (
    <div className="space-y-10 max-w-5xl mx-auto">
      {/* Title */}
      <div className="p-6 rounded-2xl bg-card border border-border space-y-2">
        <div className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full bg-cyan-500/10 text-cyan-400 border border-cyan-500/20 text-xs font-mono">
          <BookOpen className="h-3 w-3" />
          <span>Course AI630 Robotics and Planning Theory</span>
        </div>
        <h1 className="text-2xl sm:text-3xl font-extrabold text-foreground">
          Autonomous Robot Navigation &amp; Reinforcement Learning
        </h1>
        <p className="text-xs sm:text-sm text-muted-foreground leading-relaxed">
          Comprehensive academic foundation covering Markov Decision Processes, Bellman Optimality,
          Dynamic Programming, and Temporal Difference control methods.
        </p>
      </div>

      {/* Module 1: Grid Worlds & Autonomous Mobile Robots */}
      <section className="space-y-4">
        <div className="flex items-center gap-2 text-foreground font-bold text-lg">
          <Compass className="h-5 w-5 text-cyan-400" />
          <h2>1. Autonomous Navigation &amp; The Grid-World Model</h2>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs leading-relaxed text-slate-300">
          <div className="p-4 rounded-xl bg-card border border-border space-y-2">
            <h3 className="font-bold text-foreground text-sm">Autonomous Mobile Robot</h3>
            <p>
              An intelligent autonomous robot is a physical or simulated agent equipped with sensors and actuators, capable of perceiving its environment, determining an optimal sequence of decisions, and reaching designated targets without human intervention while avoiding collisions.
            </p>
          </div>
          <div className="p-4 rounded-xl bg-card border border-border space-y-2">
            <h3 className="font-bold text-foreground text-sm">Discretized Grid World</h3>
            <p>
              A 2D spatial discretization where continuous coordinate space is partitioned into an M × N matrix of cells. Each cell represents a distinct environmental location categorized as either navigable free space, an obstacle (impassable wall), a starting location, or an absorbing terminal goal state.
            </p>
          </div>
        </div>
      </section>

      {/* Module 2: Formal MDP Specification */}
      <section className="space-y-4">
        <div className="flex items-center gap-2 text-foreground font-bold text-lg">
          <Layers className="h-5 w-5 text-indigo-400" />
          <h2>2. The Markov Decision Process (MDP) Framework</h2>
        </div>

        <div className="p-5 rounded-xl bg-card border border-border space-y-4 text-xs leading-relaxed">
          <p className="text-slate-300">
            Every sequential decision-making navigation task in this platform is modeled formally as a stationary Markov Decision Process (MDP) defined by the 5-tuple:
          </p>

          <div className="p-3 rounded-lg bg-secondary/80 font-mono text-center text-sm font-bold text-cyan-400 border border-border">
            &lang; S, A, P, R, &gamma; &rang;
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 pt-2 text-slate-300">
            <div className="p-3 rounded-lg bg-secondary/40 border border-border/60">
              <strong className="text-foreground block mb-1">State Space S:</strong>
              Set of all valid 2D coordinates <code>s = (row, col)</code> in the grid world excluding static obstacles.
            </div>

            <div className="p-3 rounded-lg bg-secondary/40 border border-border/60">
              <strong className="text-foreground block mb-1">Action Space A:</strong>
              The set of directional control commands available to the robot:
              <code className="text-cyan-300 block mt-1">A = &#123; UP(0), RIGHT(1), DOWN(2), LEFT(3) &#125;</code>
            </div>

            <div className="p-3 rounded-lg bg-secondary/40 border border-border/60">
              <strong className="text-foreground block mb-1">Transition Model P(s' | s, a):</strong>
              Probability of reaching state <code>s'</code> given that action <code>a</code> was selected in state <code>s</code>. In stochastic environments, the robot achieves intended movement with probability <code>p_intended = 0.8</code> and slips laterally left or right with <code>p_slip = 0.1</code> each.
            </div>

            <div className="p-3 rounded-lg bg-secondary/40 border border-border/60">
              <strong className="text-foreground block mb-1">Reward Function R(s, a, s'):</strong>
              Immediate scalar feedback signal. Default values:
              <span className="block font-mono text-[11px] text-amber-300 mt-1">
                Goal: +100 | Step Penalty: -1.0 | Collision: -10.0
              </span>
            </div>
          </div>

          {/* The Markov Property */}
          <div className="p-4 rounded-lg bg-indigo-950/20 border border-indigo-500/30 space-y-1.5">
            <strong className="text-indigo-300 text-sm block">The Markov Property:</strong>
            <p className="text-slate-300">
              The environment satisfies the Markov property if the future state transition depends strictly on the current state and action, conditionally independent of all past history:
            </p>
            <div className="p-2 rounded bg-slate-950 font-mono text-center text-xs text-indigo-400">
              P(S_(t+1) = s', R_(t+1) = r | S_t, A_t, S_(t-1), A_(t-1), ..., S_0, A_0) = P(S_(t+1) = s', R_(t+1) = r | S_t, A_t)
            </div>
          </div>
        </div>
      </section>

      {/* Module 3: Dynamic Programming Planning */}
      <section className="space-y-4">
        <div className="flex items-center gap-2 text-foreground font-bold text-lg">
          <Brain className="h-5 w-5 text-emerald-400" />
          <h2>3. Dynamic Programming Planning (Model-Based)</h2>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
          {/* Value Iteration */}
          <div className="p-5 rounded-xl bg-card border border-border space-y-3">
            <div className="flex items-center justify-between">
              <h3 className="font-bold text-foreground text-sm">Value Iteration</h3>
              <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
                Bellman Optimality
              </span>
            </div>
            <p className="text-slate-300 leading-relaxed">
              Iteratively applies the Bellman Optimality Operator to compute the true optimal state-value function V*(s) across all grid states:
            </p>
            <div className="p-2.5 rounded bg-slate-950 font-mono text-xs text-emerald-400 overflow-x-auto text-center">
              V_(k+1)(s) &larr; max_a &sum;_(s') P(s'|s,a) [ R(s,a,s') + &gamma; V_k(s') ]
            </div>
            <p className="text-muted-foreground">
              Terminates when &Delta; = max_s |V_(k+1)(s) - V_k(s)| &lt; &theta;. The optimal policy &pi;*(s) is then extracted greedily in a single sweep.
            </p>
          </div>

          {/* Policy Iteration */}
          <div className="p-5 rounded-xl bg-card border border-border space-y-3">
            <div className="flex items-center justify-between">
              <h3 className="font-bold text-foreground text-sm">Policy Iteration</h3>
              <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-indigo-500/10 text-indigo-400 border border-indigo-500/20">
                Evaluation + Improvement
              </span>
            </div>
            <p className="text-slate-300 leading-relaxed">
              Decouples policy evaluation and policy improvement in alternating phases until policy stability is attained:
            </p>
            <div className="p-2.5 rounded bg-slate-950 font-mono text-xs text-indigo-400 space-y-1 text-center">
              <div>1. Eval: V^&pi;(s) = &sum;_(s') P(s'|s,&pi;(s)) [ R + &gamma; V^&pi;(s') ]</div>
              <div>2. Impr: &pi;'(s) = argmax_a &sum;_(s') P(s'|s,a) [ R + &gamma; V^&pi;(s') ]</div>
            </div>
            <p className="text-muted-foreground">
              Guaranteed to converge in a finite number of iterations because the policy space is finite.
            </p>
          </div>
        </div>
      </section>

      {/* Module 4: Model-Free Reinforcement Learning */}
      <section className="space-y-4">
        <div className="flex items-center gap-2 text-foreground font-bold text-lg">
          <Zap className="h-5 w-5 text-amber-400" />
          <h2>4. Model-Free Reinforcement Learning (Q-Learning vs. SARSA)</h2>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
          {/* Q-Learning */}
          <div className="p-5 rounded-xl bg-card border border-border space-y-3">
            <div className="flex items-center justify-between">
              <h3 className="font-bold text-foreground text-sm">Q-Learning (Off-Policy TD)</h3>
              <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-cyan-500/10 text-cyan-400 border border-cyan-500/20">
                Off-Policy Control
              </span>
            </div>
            <p className="text-slate-300 leading-relaxed">
              Learns the optimal action-value function Q*(s, a) directly from transition tuples (s, a, r, s') by assuming greedy action selection at state s', regardless of which exploratory action the behavior policy actually takes:
            </p>
            <div className="p-2.5 rounded bg-slate-950 font-mono text-xs text-cyan-400 text-center">
              Q(s,a) &larr; Q(s,a) + &alpha; [ r + &gamma; max_(a') Q(s',a') - Q(s,a) ]
            </div>
            <p className="text-muted-foreground">
              Because of the max operator, Q-Learning learns the optimal path directly, but can experience high variance and risk near dangerous obstacle cliffs during exploration.
            </p>
          </div>

          {/* SARSA */}
          <div className="p-5 rounded-xl bg-card border border-border space-y-3">
            <div className="flex items-center justify-between">
              <h3 className="font-bold text-foreground text-sm">SARSA (On-Policy TD)</h3>
              <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-amber-500/10 text-amber-400 border border-amber-500/20">
                On-Policy Control
              </span>
            </div>
            <p className="text-slate-300 leading-relaxed">
              Named after the transition sequence (S_t, A_t, R_(t+1), S_(t+1), A_(t+1)). Uses the actual action a' chosen by the behavior &epsilon;-greedy policy at s':
            </p>
            <div className="p-2.5 rounded bg-slate-950 font-mono text-xs text-amber-400 text-center">
              Q(s,a) &larr; Q(s,a) + &alpha; [ r + &gamma; Q(s',a') - Q(s,a) ]
            </div>
            <p className="text-muted-foreground">
              On-policy learning accounts for the robot's own exploratory mistakes, leading to safer paths with larger margins around obstacles.
            </p>
          </div>
        </div>
      </section>

      {/* Module 5: Exploration vs Exploitation */}
      <section className="space-y-4">
        <div className="flex items-center gap-2 text-foreground font-bold text-lg">
          <Sliders className="h-5 w-5 text-indigo-400" />
          <h2>5. Hyperparameters &amp; Exploration vs. Exploitation</h2>
        </div>

        <div className="p-5 rounded-xl bg-card border border-border space-y-4 text-xs leading-relaxed text-slate-300">
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
            <div className="p-3 rounded-lg bg-secondary/50 border border-border/50 space-y-1">
              <strong className="text-foreground block text-sm">Learning Rate &alpha; &isin; (0, 1]</strong>
              <p className="text-muted-foreground">
                Determines how aggressively freshly observed TD errors override existing Q-value estimates. Lower values promote stability in stochastic environments.
              </p>
            </div>

            <div className="p-3 rounded-lg bg-secondary/50 border border-border/50 space-y-1">
              <strong className="text-foreground block text-sm">Discount Factor &gamma; &isin; [0, 1)</strong>
              <p className="text-muted-foreground">
                Quantifies the present value of future rewards. Values close to 1.0 (e.g. 0.95) make the agent farsighted, optimizing long paths to the goal.
              </p>
            </div>

            <div className="p-3 rounded-lg bg-secondary/50 border border-border/50 space-y-1">
              <strong className="text-foreground block text-sm">Exploration Epsilon &epsilon;</strong>
              <p className="text-muted-foreground">
                Probability of selecting a random action instead of the current greedy choice. Decaying schedules ensure early exploration and late convergence.
              </p>
            </div>
          </div>
        </div>
      </section>
    </div>
  );
};
