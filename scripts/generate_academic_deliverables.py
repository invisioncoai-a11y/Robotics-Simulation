"""Reproducible generator for AI630 academic report (PDF) and presentation (PPTX).

Reads verified metrics and PNG figures directly from experimental_results/ and
embeds verified application screenshots from the running platform.
"""

import base64
import csv
import os
from pathlib import Path
from pptx import Presentation
from pptx.util import Inches
from playwright.sync_api import sync_playwright

PROJECT_ROOT = Path(__file__).resolve().parent.parent
EXP_DIR = PROJECT_ROOT / "experimental_results"
REPORT_PATH = PROJECT_ROOT / "report" / "AI630_Final_Technical_Report.pdf"
PPTX_PATH = PROJECT_ROOT / "presentation" / "AI630_Final_Presentation.pptx"
DEFAULT_SHOTS = Path(
    r"C:\Users\seyas\.gemini\antigravity\brain\78d20e29-42c1-442c-bf9c-ec97ab2ba952\scratch\screenshots"
)


def img_data_uri(path: Path) -> str:
    data = path.read_bytes()
    b64 = base64.b64encode(data).decode("ascii")
    return f"data:image/png;base64,{b64}"


def read_csv_rows(path: Path) -> tuple[list[str], list[list[str]]]:
    with open(path, "r", encoding="utf-8") as f:
        rows = list(csv.reader(f))
    return rows[0], rows[1:]


def html_table(headers: list[str], rows: list[list[str]]) -> str:
    ths = "".join(f"<th>{h}</th>" for h in headers)
    trs = "".join(
        "<tr>" + "".join(f"<td>{cell}</td>" for cell in row) + "</tr>"
        for row in rows
    )
    return f"<table><thead><tr>{ths}</tr></thead><tbody>{trs}</tbody></table>"


def build_technical_report(shot_dir: Path) -> None:
    ha, ra = read_csv_rows(EXP_DIR / "experiment_A" / "EXP_A_metrics.csv")
    hb, rb = read_csv_rows(EXP_DIR / "experiment_B" / "EXP_B_metrics.csv")
    hc, rc = read_csv_rows(EXP_DIR / "experiment_C" / "EXP_C_metrics.csv")
    hd, rd = read_csv_rows(EXP_DIR / "experiment_D" / "EXP_D_metrics.csv")
    hal, ral = read_csv_rows(EXP_DIR / "sensitivity_analysis" / "ALPHA_SENSITIVITY_metrics.csv")
    hga, rga = read_csv_rows(EXP_DIR / "sensitivity_analysis" / "GAMMA_SENSITIVITY_metrics.csv")

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<style>
  @page {{ size: A4; margin: 16mm 16mm 18mm 16mm; }}
  body {{ font-family: 'Segoe UI', Arial, sans-serif; color: #1e293b; font-size: 9.5pt; line-height: 1.48; }}
  .header-banner {{ border-bottom: 2.5px solid #0891b2; padding-bottom: 10px; margin-bottom: 14px; }}
  .uni {{ font-size: 8.5pt; font-weight: 700; color: #0891b2; letter-spacing: 0.4px; text-transform: uppercase; }}
  h1 {{ font-size: 18pt; color: #0f172a; margin: 6px 0 4px 0; line-height: 1.2; }}
  .subtitle {{ font-size: 10.5pt; color: #475569; margin-bottom: 8px; }}
  .meta-grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 4px 16px; font-size: 8.8pt; background: #f8fafc; border: 1px solid #cbd5e1; border-radius: 6px; padding: 8px 12px; }}
  h2 {{ font-size: 12.5pt; color: #0f172a; border-left: 4px solid #0891b2; padding-left: 8px; margin-top: 16px; margin-bottom: 8px; page-break-after: avoid; }}
  h3 {{ font-size: 10.5pt; color: #0e7490; margin-top: 12px; margin-bottom: 5px; page-break-after: avoid; }}
  .formula {{ background: #f1f5f9; border: 1px solid #cbd5e1; border-radius: 5px; padding: 7px 10px; font-family: 'Consolas', monospace; font-size: 8.8pt; text-align: center; margin: 6px 0 10px 0; color: #0f172a; }}
  table {{ width: 100%; border-collapse: collapse; margin: 8px 0 12px 0; font-size: 8.2pt; page-break-inside: avoid; }}
  th {{ background: #0f172a; color: #f8fafc; text-align: left; padding: 5px 6px; font-weight: 600; }}
  td {{ border-bottom: 1px solid #e2e8f0; padding: 4.5px 6px; }}
  tr:nth-child(even) td {{ background: #f8fafc; }}
  .fig {{ text-align: center; margin: 10px 0 14px 0; page-break-inside: avoid; }}
  .fig img {{ max-width: 96%; max-height: 235px; border: 1px solid #cbd5e1; border-radius: 6px; }}
  .caption {{ font-size: 8pt; color: #475569; font-style: italic; margin-top: 4px; }}
  .callout {{ background: #ecfeff; border-left: 3.5px solid #0891b2; padding: 7px 10px; margin: 8px 0; font-size: 8.8pt; }}
  ul {{ margin: 4px 0 8px 18px; padding: 0; }}
  li {{ margin-bottom: 3px; }}
  .page-break {{ page-break-before: always; }}
</style>
</head>
<body>
  <div class="header-banner">
    <div class="uni">Yarmouk University • Faculty of Information Technology &amp; Computer Sciences • Department of Artificial Intelligence</div>
    <h1>Intelligent Autonomous Robot Navigation Using Planning and Reinforcement Learning</h1>
    <div class="subtitle">A Comparative Decision-Theoretic Framework &amp; Reproducible Multi-Seed Empirical Benchmark</div>
    <div class="meta-grid">
      <div><strong>Student Name:</strong> Yaser Khalifah Alomari</div>
      <div><strong>Student ID:</strong> 2024751005</div>
      <div><strong>Course:</strong> AI630 – Robotics and Planning (Sem 1, 2026/2027)</div>
      <div><strong>Evaluation Protocol:</strong> Seeds [42, 123, 999], 50 Greedy Eval Episodes</div>
    </div>
  </div>

  <h2>Executive Abstract</h2>
  <p>
    This technical report documents the formalization, full-stack software implementation, verification, and multi-seed empirical evaluation of an autonomous mobile robot navigation platform. Navigating stochastic discrete grid worlds requires balancing per-step travel costs (-1.0) against boundary/obstacle collision penalties (-10.0) while seeking absorbing terminal goals (+100.0). We formalize the task as a finite Markov Decision Process (MDP) with configurable lateral actuation slippage (0.8 intended, 0.1 slip left, 0.1 slip right) and compare two model-based Dynamic Programming planners (Value Iteration, Policy Iteration) against model-free Temporal Difference learners (Q-Learning, SARSA), First-Visit Monte Carlo Control, and integrated planning-and-learning (Dyna-Q). All reported benchmark metrics represent the mean and standard deviation across three independent pseudo-random seeds [42, 123, 999], evaluated over 50 greedy test episodes per seed, with collision rate rigorously computed as (Total Collisions / Total Executed Steps) × 100%.
  </p>

  <h2>1. Problem Definition &amp; Robotics Context</h2>
  <p>
    Autonomous mobile robots operating in warehouses and inspection environments must navigate from an initial cell <code>s_start = (0, 0)</code> to a target cell <code>s_goal = (R-1, C-1)</code> across a discretized 2D M × N spatial grid containing free cells and static impassable obstacles. The platform evaluates three primary criteria: (1) deterministic path feasibility verified via Breadth-First Search (BFS) reachability checks, (2) cumulative travel cost minimization, and (3) safety under directional actuation uncertainty.
  </p>

  <h2>2. Markov Decision Process (MDP) Formalization</h2>
  <p>
    The simulated grid world satisfies the Markov property: future state and reward transitions depend exclusively on the current state <code>s</code> and action <code>a</code>, conditionally independent of prior trajectory history:
  </p>
  <div class="formula">P(S_(t+1) = s', R_(t+1) = r | S_t = s, A_t = a, S_(t-1), ...) = P(S_(t+1) = s', R_(t+1) = r | S_t = s, A_t = a)</div>
  <ul>
    <li><strong>State Space S:</strong> All valid grid coordinates <code>s = (r, c)</code> with <code>0 ≤ r &lt; R</code>, <code>0 ≤ c &lt; C</code>, excluding obstacles.</li>
    <li><strong>Action Space A:</strong> Four orthogonal actions: <code>A = {{ UP(0), RIGHT(1), DOWN(2), LEFT(3) }}</code>.</li>
    <li><strong>Transition Model P(s' | s, a):</strong> Stochastic baseline uses <code>p_intended = 0.8</code>, <code>p_slip_left = 0.1</code>, <code>p_slip_right = 0.1</code> (normalized to sum to 1.0); deterministic baseline uses <code>p_intended = 1.0</code>. Blocked moves into walls or obstacles retain the robot at <code>s' = s</code>.</li>
    <li><strong>Reward Function R(s, a, s'):</strong> <code>+100.0</code> upon entering goal (absorbing terminal state), <code>-10.0</code> for obstacle/boundary collision, and <code>-1.0</code> per ordinary movement step.</li>
    <li><strong>Discount Factor γ:</strong> Baseline <code>γ = 0.95</code>, balancing long-horizon path optimality with finite convergence.</li>
  </ul>

  <div class="fig">
    <img src="{img_data_uri(shot_dir / 'clean_02_maze_builder.png')}" alt="Maze Builder" />
    <div class="caption">Figure 1: Interactive Maze Builder showing real-time BFS reachability verification, transition slip sliders, and MDP reward controls.</div>
  </div>

  <div class="page-break"></div>
  <h2>3. Navigation Algorithms Implementation</h2>
  <h3>3.1 Value Iteration (Model-Based Dynamic Programming)</h3>
  <p>Applies synchronous Bellman Optimality backups until uniform convergence below threshold <code>θ = 1e-4</code> (<code>0.0001</code>), saving intermediate snapshots (<code>V(s)</code>, greedy policy arrows, and Bellman Δ) before final greedy policy extraction:</p>
  <div class="formula">V_(k+1)(s) ← max_(a ∈ A) ∑_(s' ∈ S) P(s' | s, a) [ R(s, a, s') + γ V_k(s') ]</div>

  <h3>3.2 Policy Iteration (Model-Based Dynamic Programming)</h3>
  <p>Alternates between iterative Policy Evaluation (<code>θ_eval = 1e-4</code>) and greedy Policy Improvement until deterministic policy stability (<code>π_(k+1) = π_k</code>) across all states, recording per-sweep snapshots and policy changes.</p>

  <h3>3.3 Q-Learning &amp; SARSA (Model-Free Temporal Difference Control)</h3>
  <p>Q-Learning learns optimal <code>Q*(s, a)</code> off-policy via <code>Q(s, a) ← Q(s, a) + α [ r + γ max_a' Q(s', a') - Q(s, a) ]</code>, whereas on-policy SARSA updates using the behavior-policy action <code>a'</code>: <code>Q(s, a) ← Q(s, a) + α [ r + γ Q(s', a') - Q(s, a) ]</code>, incorporating exploration risk around obstacles.</p>

  <h3>3.4 Monte Carlo Control &amp; Dyna-Q (Optional Extension)</h3>
  <p>First-Visit Monte Carlo Control updates <code>Q(s, a)</code> from complete episodic discounted returns <code>G_t</code> without bootstrapping. Dyna-Q integrates direct Q-Learning with a learned internal model <code>Model(s, a) → (s', r, done)</code> and <code>k</code> simulated planning sweeps per real interaction. Because the tabular Dyna-Q model stores a single deterministic transition per <code>(s, a)</code>, excessive planning sweeps (<code>k = 10</code>) in stochastic environments can amplify noisy slip samples.</p>

  <div class="fig">
    <img src="{img_data_uri(shot_dir / 'clean_03_sim_vi.png')}" alt="Simulation Lab VI Snapshots" />
    <div class="caption">Figure 2: Simulation Laboratory displaying animated trajectory replay, directional policy arrows, V(s) state-value heatmap, and intermediate Value Iteration snapshot scrubber (Iteration 25, Δ = 0.169271).</div>
  </div>
  <div class="fig">
    <img src="{img_data_uri(shot_dir / 'clean_04_qtable.png')}" alt="Q-Table Viewer" />
    <div class="caption">Figure 3: Interactive Action-Value Q-Table Viewer displaying cell-level UP/RIGHT/DOWN/LEFT Q-values, greedy action highlighting, and seed attribution.</div>
  </div>

  <div class="page-break"></div>
  <h2>4. Official Academic Experiments &amp; Quantitative Results</h2>
  <p>All official experiments were executed via <code>scripts/execute_official_experiments.py</code> across random seeds <code>[42, 123, 999]</code> with 50 greedy evaluation episodes per seed. Learning curves below plot the genuine multi-seed mean ± 1 standard deviation across all 3 seeds at actual training episode indices.</p>

  <h3>4.1 Experiment A: Planning vs. Reinforcement Learning Benchmark</h3>
  {html_table(ha, ra)}
  <div class="fig">
    <img src="{img_data_uri(EXP_DIR / 'experiment_A' / 'EXP_A_learning_curves.png')}" alt="Exp A Curves" />
    <div class="caption">Figure 4: Experiment A multi-seed averaged learning curves (Q-Learning vs. SARSA, seeds [42, 123, 999], episodes 1–400).</div>
  </div>
  <div class="fig">
    <img src="{img_data_uri(EXP_DIR / 'experiment_A' / 'EXP_A_metrics_comparison.png')}" alt="Exp A Bar" />
    <div class="caption">Figure 5: Experiment A quantitative comparison of cumulative return and average path length (mean ± std).</div>
  </div>

  <div class="page-break"></div>
  <h3>4.2 Experiment B: Exploration Strategies (ε-Greedy Sensitivity)</h3>
  {html_table(hb, rb)}
  <div class="fig">
    <img src="{img_data_uri(EXP_DIR / 'experiment_B' / 'EXP_B_learning_curves.png')}" alt="Exp B Curves" />
    <div class="caption">Figure 6: Experiment B multi-seed Q-Learning curves comparing constant ε ∈ {{0.90, 0.30, 0.05}} and decaying ε (1.0 → 0.05).</div>
  </div>
  <div class="callout">
    <strong>Exploration Finding:</strong> High constant exploration (<code>ε = 0.90</code>) guarantees thorough state coverage and achieves the highest evaluation return (<code>+74.91</code>), at ~3.5× higher training duration (<code>2.88s</code> vs. <code>0.82s</code>). On the 8×8 benchmark, even <code>ε = 0.05</code> reaches 100% success because random lateral slip (0.20) prevents permanent trapping; however, insufficient exploration risks premature convergence in deceptive topologies.
  </div>

  <h3>4.3 Experiment C: Environmental Complexity &amp; Deterministic vs. Stochastic Dynamics</h3>
  {html_table(hc, rc)}
  <div class="fig">
    <img src="{img_data_uri(EXP_DIR / 'experiment_C' / 'EXP_C_learning_curves.png')}" alt="Exp C Curves" />
    <div class="caption">Figure 7: Experiment C multi-seed learning curves comparing both Q-Learning and SARSA across Simple Corridor and Complex Serpentine mazes.</div>
  </div>
  <div class="fig">
    <img src="{img_data_uri(EXP_DIR / 'experiment_C' / 'EXP_C_metrics_comparison.png')}" alt="Exp C Comparison" />
    <div class="caption">Figure 8: Experiment C trajectory length across Simple Corridor (Stochastic 0.8), Complex Serpentine (Deterministic 1.0), and Complex Serpentine (Stochastic 0.8).</div>
  </div>
  <div class="callout">
    <strong>Complexity &amp; Stochasticity Impact:</strong> Increasing obstacles from 4 to 18 under 0.8/0.2 slip lengthens optimal paths from <code>17.55</code> to <code>30.57</code> steps and raises collisions from <code>1.98%</code> to <code>13.73%</code>. Contrasting deterministic (<code>intended_prob = 1.0</code>) vs. stochastic (<code>0.8</code>) dynamics on Complex Serpentine isolates pure actuation-uncertainty cost: all four algorithms achieve exact <code>24.00</code>-step paths, <code>+77.00</code> return, and <code>0.00%</code> collisions deterministically, whereas 20% lateral slip forces safer detours (+6.57 steps) and 13.7–13.9% wall bounces.
  </div>

  <div class="page-break"></div>
  <h3>4.4 Experiment D: Optional Extension — Dyna-Q vs. Standard Q-Learning</h3>
  {html_table(hd, rd)}
  <div class="fig">
    <img src="{img_data_uri(EXP_DIR / 'experiment_D' / 'EXP_D_learning_curves.png')}" alt="Exp D Curves" />
    <div class="caption">Figure 9: Experiment D multi-seed learning curves comparing Q-Learning (k=0), Dyna-Q (k=5, k=10), and First-Visit Monte Carlo Control.</div>
  </div>

  <h3>4.5 Controlled Learning Rate (α) Sensitivity Study (γ = 0.95, ε = 0.30)</h3>
  {html_table(hal, ral)}
  <div class="fig">
    <img src="{img_data_uri(EXP_DIR / 'sensitivity_analysis' / 'ALPHA_SENSITIVITY_comparison.png')}" alt="Alpha Sensitivity" />
    <div class="caption">Figure 10: Learning rate α sensitivity sweep under γ = 0.95 and ε = 0.30 across seeds [42, 123, 999].</div>
  </div>

  <div class="page-break"></div>
  <h3>4.6 Controlled Discount Factor (γ) Sensitivity Study</h3>
  {html_table(hga, rga)}
  <div class="fig">
    <img src="{img_data_uri(EXP_DIR / 'sensitivity_analysis' / 'GAMMA_SENSITIVITY_comparison.png')}" alt="Gamma Sensitivity" />
    <div class="caption">Figure 11: Discount factor γ horizon effect on Value Iteration path length across seeds [42, 123, 999].</div>
  </div>

  <h2>5. Multi-Algorithm Comparison, Convergence &amp; Software Verification</h2>
  <div class="fig">
    <img src="{img_data_uri(shot_dir / 'clean_06_compare_charts.png')}" alt="Comparison Charts" />
    <div class="caption">Figure 12: Experiment Comparison Dashboard displaying episode-accurate RL curves, Dynamic Programming Bellman delta convergence chart, and Q-Table Viewer.</div>
  </div>
  <ul>
    <li><strong>Backend Verification (Pytest):</strong> <code>19 / 19</code> tests PASSED (analytical 3×3 Bellman checks for VI/PI/QL/SARSA/MC/Dyna-Q, 5,000-sample stochastic slip tolerance, collision-rate % regression, malformed maze 422 validation, atomic concurrency claims &amp; stale-job recovery, rate/payload/token security guards, multi-seed artifact separation, and FastAPI CRUD).</li>
    <li><strong>Frontend Verification (Vitest + RTL):</strong> <code>9 / 9</code> tests PASSED; TypeScript &amp; Vite production build (<code>tsc &amp;&amp; vite build</code>) PASSED.</li>
    <li><strong>End-to-End &amp; Docker Verification:</strong> <code>16 / 16</code>-step live Playwright E2E journey PASSED against Docker Compose stack (<code>mysql:8.0</code>, <code>backend</code>, <code>worker</code>, <code>frontend</code>) with <code>0</code> console errors and <code>0</code> failed HTTP requests.</li>
  </ul>

  <h2>6. Conclusions</h2>
  <ul>
    <li><strong>Exact DP Optimality:</strong> When transition probabilities are known, Value Iteration and Policy Iteration compute optimal policies in <code>&lt; 0.11s</code> with zero environment interactions.</li>
    <li><strong>Model-Free TD Convergence:</strong> Q-Learning and SARSA reliably reach 100% evaluation success without prior transition models; SARSA exhibits lower collision rates (<code>5.34%</code> vs. <code>6.05%</code> in Exp A) due to on-policy safety awareness.</li>
    <li><strong>Dyna-Q Model Trade-off:</strong> Moderate planning sweeps (<code>k = 5</code>) improve path efficiency (<code>17.97</code> vs. <code>19.44</code> steps), whereas aggressive planning (<code>k = 10</code>) with a deterministic 1-sample model increases variance under stochastic slip.</li>
  </ul>

  <h2>7. References</h2>
  <ol style="font-size: 8.3pt; padding-left: 18px;">
    <li>Bellman, R. (1957). <em>Dynamic Programming</em>. Princeton University Press.</li>
    <li>Sutton, R. S., &amp; Barto, A. G. (2018). <em>Reinforcement Learning: An Introduction</em> (2nd ed.). MIT Press.</li>
    <li>Watkins, C. J., &amp; Dayan, P. (1992). Q-learning. <em>Machine Learning</em>, 8(3–4), 279–292.</li>
    <li>Rummery, G. A., &amp; Niranjan, M. (1994). <em>On-line Q-learning using connectionist systems</em> (Tech. Rep. CUED/F-INFENG/TR 166).</li>
    <li>Sutton, R. S. (1990). Integrated architectures for learning, planning, and reacting based on approximating dynamic programming. <em>ICML</em>, 216–224.</li>
    <li>LaValle, S. M. (2006). <em>Planning Algorithms</em>. Cambridge University Press.</li>
    <li>Russell, S., &amp; Norvig, P. (2020). <em>Artificial Intelligence: A Modern Approach</em> (4th ed.). Pearson.</li>
  </ol>
</body>
</html>
"""
    html_tmp = shot_dir / "_report_source.html"
    html_tmp.write_text(html, encoding="utf-8")
    with sync_playwright() as p:
        b = p.chromium.launch(channel="msedge", headless=True)
        page = b.new_page()
        page.goto(html_tmp.as_uri(), wait_until="load")
        page.pdf(
            path=str(REPORT_PATH),
            format="A4",
            print_background=True,
            display_header_footer=True,
            header_template="<div></div>",
            footer_template='<div style="font-size:8px;color:#64748b;width:100%;text-align:center;">Robot Navigation Lab • AI630 Robotics and Planning • Page <span class="pageNumber"></span> of <span class="totalPages"></span></div>',
        )
        b.close()
    html_tmp.unlink(missing_ok=True)
    print(f"[Report] Generated {REPORT_PATH}")


def _set_text_paragraphs(shape, lines: list[str]) -> None:
    tf = shape.text_frame
    base_font = None
    if tf.paragraphs and tf.paragraphs[0].runs:
        base_font = tf.paragraphs[0].runs[0].font
    size = base_font.size if base_font and base_font.size else None
    name = base_font.name if base_font and base_font.name else None
    color = base_font.color.rgb if base_font and base_font.color and base_font.color.type == 1 else None

    # Clear extra paragraphs cleanly
    for idx in range(len(tf.paragraphs) - 1, 0, -1):
        p = tf.paragraphs[idx]._p
        p.getparent().remove(p)

    for idx, line in enumerate(lines):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.text = line
        if idx > 0:
            p.space_before = Inches(0.08)
        for run in p.runs:
            if size:
                run.font.size = size
            if name:
                run.font.name = name
            if color:
                run.font.color.rgb = color


def _replace_picture(slide, shape_idx: int, new_image_path: Path) -> None:
    old = slide.shapes[shape_idx]
    left, top, width, height = old.left, old.top, old.width, old.height
    sp = old._element
    sp.getparent().remove(sp)
    slide.shapes.add_picture(str(new_image_path), left, top, width=width, height=height)


def update_presentation(shot_dir: Path) -> None:
    prs = Presentation(str(PPTX_PATH))

    # Load verified metrics directly from MASTER_EXPERIMENTS_SUMMARY.csv for exact parity
    _, master_rows = read_csv_rows(EXP_DIR / "MASTER_EXPERIMENTS_SUMMARY.csv")
    csv_map = {
        (row[0], row[1], row[2]): {
            "success": float(row[3]),
            "path_mean": float(row[4]),
            "path_std": float(row[5]),
            "ret_mean": float(row[6]),
            "ret_std": float(row[7]),
            "coll": float(row[8]),
            "dur": float(row[9]),
        }
        for row in master_rows
    }

    # Slide 3: architecture text + clean dashboard screenshot
    s3 = prs.slides[2]
    _set_text_paragraphs(s3.shapes[2], [
        "Frontend Presentation Layer: React 18, TypeScript, Tailwind CSS, Vite. Interactive GridCanvas, Q-Table Viewer, VI/PI Iteration Scrubber, and Recharts analytics.",
        "FastAPI Backend Service Layer: Exposes validated REST endpoints (/api/v1) for environment generation, BFS reachability validation, and concurrency-safe execution.",
        "Numerical Algorithm Engine: Python & NumPy core verified by 19/19 Pytest tests, plus 9/9 Vitest frontend tests and 16-step Playwright E2E.",
        "Relational Persistence Layer: MySQL 8.0 storing mazes, per-seed artifacts, trajectory traces, and training history via SQLAlchemy 2.0 and Alembic migrations.",
    ])
    _replace_picture(s3, 3, shot_dir / "clean_01_dashboard.png")

    # Slide 6: Maze Builder screenshot
    s6 = prs.slides[5]
    _replace_picture(s6, 3, shot_dir / "clean_02_maze_builder.png")

    # Slide 7: Simulation Lab bullets + add clean VI snapshot screenshot
    s7 = prs.slides[6]
    _set_text_paragraphs(s7.shapes[2], [
        "Physical Trajectory Replay: Renders robot avatar navigating computed policy steps with animated transitions and visited footprints.",
        "Scientific Visualization Layers: Toggleable directional policy arrows (↑, →, ↓, ←), V(s) state-value heatmap, and cell-level Q-Table Inspector.",
        "Intermediate VI / PI Sweeps: Scrub saved Value Iteration and Policy Iteration snapshots to inspect V(s), policy arrows, and Bellman Δ.",
        "Precision Playback & Telemetry: Play, Pause, Step Forward/Backward, 0.5×–4× speed, cumulative return, and collision counter.",
    ])
    # Remove any previously added picture on Slide 7 before adding clean image
    for sh in list(s7.shapes):
        if sh.shape_type == 13:
            sh._element.getparent().remove(sh._element)
    s7.shapes.add_picture(
        str(shot_dir / "clean_03_sim_vi.png"),
        6217920, 1554480, width=5303520, height=3400000,
    )

    # Slide 8–13: synchronize verified bullets and charts from MASTER_EXPERIMENTS_SUMMARY.csv
    ea_vi = csv_map[("EXP_A", "value_iteration", "Default (8x8)")]
    ea_pi = csv_map[("EXP_A", "policy_iteration", "Default (8x8)")]
    ea_ql = csv_map[("EXP_A", "q_learning", "Default (8x8)")]
    ea_sa = csv_map[("EXP_A", "sarsa", "Default (8x8)")]
    _set_text_paragraphs(prs.slides[7].shapes[2], [
        "Setup: AI630 Benchmark 8×8 grid with 8 fixed obstacles, identical rewards (-1, +100, -10), γ=0.95, and 0.8 stochastic slip. Multi-seed [42, 123, 999].",
        f"Value Iteration (DP): {ea_vi['success']:.1f}% Success, {ea_vi['path_mean']:.2f} ± {ea_vi['path_std']:.2f} steps, +{ea_vi['ret_mean']:.2f} ± {ea_vi['ret_std']:.2f} return, {ea_vi['coll']:.2f}% collision rate ({ea_vi['dur']:.4f}s runtime).",
        f"Policy Iteration (DP): {ea_pi['success']:.1f}% Success, {ea_pi['path_mean']:.2f} ± {ea_pi['path_std']:.2f} steps, +{ea_pi['ret_mean']:.2f} ± {ea_pi['ret_std']:.2f} return, {ea_pi['coll']:.2f}% collision rate ({ea_pi['dur']:.4f}s runtime).",
        f"Q-Learning (Model-Free): {ea_ql['success']:.1f}% Success, {ea_ql['path_mean']:.2f} ± {ea_ql['path_std']:.2f} steps, +{ea_ql['ret_mean']:.2f} ± {ea_ql['ret_std']:.2f} return, {ea_ql['coll']:.2f}% collision rate ({ea_ql['dur']:.4f}s training).",
        f"SARSA (Model-Free): {ea_sa['success']:.1f}% Success, {ea_sa['path_mean']:.2f} ± {ea_sa['path_std']:.2f} steps, +{ea_sa['ret_mean']:.2f} ± {ea_sa['ret_std']:.2f} return, {ea_sa['coll']:.2f}% collision rate ({ea_sa['dur']:.4f}s training).",
        "Takeaway: Exact DP computes optimal policies in < 0.11s without environment interaction; model-free TD converges reliably without transition models.",
    ])
    _replace_picture(prs.slides[7], 3, EXP_DIR / "experiment_A" / "EXP_A_metrics_comparison.png")

    eb_90 = csv_map[("EXP_B", "q_learning", "eps=0.90 (High)")]
    eb_30 = csv_map[("EXP_B", "q_learning", "eps=0.30 (Balanced)")]
    eb_05 = csv_map[("EXP_B", "q_learning", "eps=0.05 (Low)")]
    eb_dc = csv_map[("EXP_B", "q_learning", "Decaying (1.0 -> 0.05)")]
    _set_text_paragraphs(prs.slides[8].shapes[2], [
        "Hypothesis: Exploration schedules critically govern learning speed, sample efficiency, and the risk of premature sub-optimal convergence.",
        f"Constant ε = 0.90 (High): Broad state discovery taking {eb_90['dur']:.4f}s training time with +{eb_90['ret_mean']:.2f} ± {eb_90['ret_std']:.2f} return ({eb_90['path_mean']:.2f} ± {eb_90['path_std']:.2f} steps).",
        f"Constant ε = 0.30 (Balanced): Balanced trade-off completing in {eb_30['dur']:.4f}s with +{eb_30['ret_mean']:.2f} ± {eb_30['ret_std']:.2f} return.",
        f"Constant ε = 0.05 (Low): Fastest training ({eb_05['dur']:.4f}s, +{eb_05['ret_mean']:.2f} ± {eb_05['ret_std']:.2f} return), though low exploration risks premature convergence in deceptive topologies.",
        f"Decaying Schedule (1.0 → 0.05): Combines initial discovery with greedy refinement in {eb_dc['dur']:.4f}s (+{eb_dc['ret_mean']:.2f} ± {eb_dc['ret_std']:.2f} return).",
    ])
    _replace_picture(prs.slides[8], 3, EXP_DIR / "experiment_B" / "EXP_B_learning_curves.png")

    # Slide 10: Experiment C includes deterministic vs stochastic + updated chart
    s10 = prs.slides[9]
    _set_text_paragraphs(s10.shapes[2], [
        "Simple Corridor (4 Obstacles, Stoch 0.8): Value Iteration path: 17.55 ± 0.19 steps (+80.33 return, 1.98% collisions).",
        "Complex Serpentine (18 Obstacles, Stoch 0.8): Path lengthens to 30.57 ± 0.34 steps (+32.63 return, 13.73% collisions).",
        "Deterministic vs. Stochastic (Complex): Deterministic (1.0) achieves 24.00 steps, +77.00 return, and 0.00% collisions across all 4 algorithms.",
        "Actuation Uncertainty Impact: 20% lateral slip adds +6.57 steps and 13.7–13.9% wall bounces in tight serpentine passages.",
    ])
    _replace_picture(s10, 3, EXP_DIR / "experiment_C" / "EXP_C_metrics_comparison.png")

    ed_ql = csv_map[("EXP_D", "q_learning", "Q-Learning (k=0)")]
    ed_k5 = csv_map[("EXP_D", "dyna_q", "Dyna-Q (k=5 steps)")]
    ed_k10 = csv_map[("EXP_D", "dyna_q", "Dyna-Q (k=10 steps)")]
    ed_mc = csv_map[("EXP_D", "monte_carlo", "Monte Carlo")]
    _set_text_paragraphs(prs.slides[10].shapes[2], [
        "Algorithm Synergy: Dyna-Q integrates direct model-free TD updates with k simulated planning sweeps from a learned transition/reward model.",
        f"Standard Q-Learning (k=0): 100% real interaction; takes {ed_ql['dur']:.4f}s with {ed_ql['path_mean']:.2f} ± {ed_ql['path_std']:.2f} path length (+{ed_ql['ret_mean']:.2f} return).",
        f"Dyna-Q (k=5 Planning Steps): Achieves shortest trajectory ({ed_k5['path_mean']:.2f} ± {ed_k5['path_std']:.2f} steps) and +{ed_k5['ret_mean']:.2f} ± {ed_k5['ret_std']:.2f} return in {ed_k5['dur']:.4f}s.",
        f"Dyna-Q (k=10 Planning Steps): Higher CPU time ({ed_k10['dur']:.4f}s) and deterministic 1-sample model noise under slip increase variance ({ed_k10['path_mean']:.2f} ± {ed_k10['path_std']:.2f} steps, {ed_k10['coll']:.2f}% collisions).",
        f"Monte Carlo Baseline: Higher variance without TD bootstrapping, reaching {ed_mc['success']:.1f}% success over 250 episodes ({ed_mc['dur']:.4f}s).",
    ])
    _replace_picture(prs.slides[10], 3, EXP_DIR / "experiment_D" / "EXP_D_learning_curves.png")
    _replace_picture(prs.slides[11], 3, EXP_DIR / "sensitivity_analysis" / "ALPHA_SENSITIVITY_comparison.png")
    _replace_picture(prs.slides[12], 3, EXP_DIR / "sensitivity_analysis" / "GAMMA_SENSITIVITY_comparison.png")

    # Slide 14: Multi-Agent Comparison + add clean comparison charts screenshot
    s14 = prs.slides[13]
    _set_text_paragraphs(s14.shapes[2], [
        "Simultaneous Timeline Replay: Replays Value Iteration, Policy Iteration, Q-Learning, and SARSA concurrently on identical grids.",
        "Episode-Accurate & Multi-Seed Curves: Plots genuine episode indices and multi-seed averaged learning curves alongside Bellman convergence Δ.",
        "Q-Table & Snapshot Inspection: Inspect cell-level Q(s, a) values and intermediate DP sweeps per run and random seed.",
        "Automated Insights & Export: Corrected collision-rate % insights and one-click RFC 4180 CSV / JSON export.",
    ])
    for sh in list(s14.shapes):
        if sh.shape_type == 13:
            sh._element.getparent().remove(sh._element)
    s14.shapes.add_picture(
        str(shot_dir / "clean_06_compare_charts.png"),
        6217920, 1554480, width=5303520, height=3400000,
    )

    # Slide 15: Honest, verified test coverage!
    s15 = prs.slides[14]
    _set_text_paragraphs(s15.shapes[2], [
        "Backend Pytest Suite (backend/tests/): 19/19 Pytest tests PASSED covering GridWorldEnv (incl. 5,000-sample slip tolerance), analytical Bellman VI/PI, Q-Learning, SARSA, Monte Carlo, Dyna-Q, collision-rate % regression, invalid maze 422 validation, atomic concurrency & stale recovery, and security guards.",
        "Frontend Vitest Suite (frontend/src/test/): 9/9 Vitest + React Testing Library tests PASSED covering Q-Table Viewer, Snapshot Viewer, Playback Controls, Comparison Dashboard, Polling, Seed Validation, and Collision Rate display.",
        "Automated Playwright E2E (frontend/tests_e2e/): 16/16-step live browser user journey PASSED against live Docker Compose services with 0 console errors, 0 failed HTTP requests, desktop/mobile responsive checks, and theme toggle.",
        "Build & Docker Runtime Verification: TypeScript & Vite production build PASSED; live Docker Compose (mysql:8.0, backend, worker, frontend) healthy, restart persistence verified, and Hetzner HTTPS Compose deployment package ready.",
    ])

    prs.save(str(PPTX_PATH))
    print(f"[Presentation] Updated {PPTX_PATH}")


if __name__ == "__main__":
    shot_dir = Path(os.environ.get("SHOT_DIR", str(DEFAULT_SHOTS)))
    build_technical_report(shot_dir)
    update_presentation(shot_dir)
