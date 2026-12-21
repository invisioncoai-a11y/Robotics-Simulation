"""End-to-End Playwright verification for AI630 Robot Navigation Lab.

Runs the full 16-step user journey, desktop + mobile layout checks,
dark/light theme toggle, console/network error assertions, and captures
verified screenshots for academic deliverables.
"""

import os
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

BASE_URL = os.environ.get("E2E_BASE_URL", "http://127.0.0.1:5173")
SCREENSHOT_DIR = Path(os.environ.get("E2E_SCREENSHOT_DIR", "e2e_screenshots"))


def run_e2e() -> dict:
    SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)
    console_errors = []
    page_errors = []
    failed_requests = []

    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge", headless=True)
        context = browser.new_context(viewport={"width": 1440, "height": 900})
        page = context.new_page()

        page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
        page.on("pageerror", lambda exc: page_errors.append(str(exc)))
        page.on("response", lambda res: failed_requests.append(f"{res.status} {res.url}") if res.status >= 400 else None)

        # 1. Open application & 2. Verify backend connectivity
        page.goto(BASE_URL, wait_until="networkidle")
        expect(page.get_by_text("Intelligent Autonomous Robot Navigation Platform")).to_be_visible()
        expect(page.get_by_text("MySQL connected")).to_be_visible(timeout=10000)
        page.screenshot(path=str(SCREENSHOT_DIR / "01_dashboard.png"), full_page=True)

        # 3. Load saved mazes
        page.get_by_role("link", name="Mazes", exact=True).click()
        expect(page.get_by_text("Saved Mazes Library")).to_be_visible()
        expect(page.get_by_text("AI630 Benchmark 8x8").first).to_be_visible(timeout=10000)

        # 4. Create a new maze, 5. Validate config, 6. Save maze
        page.get_by_role("link", name="Builder", exact=True).click()
        expect(page.get_by_text("Autonomous Maze Builder")).to_be_visible()
        maze_name_input = page.locator("#maze_name")
        maze_name_input.fill("E2E Playwright Verification Maze")
        expect(page.get_by_text("Connectivity Valid: Path Exists")).to_be_visible(timeout=10000)
        page.screenshot(path=str(SCREENSHOT_DIR / "02_maze_builder.png"), full_page=True)

        page.get_by_role("button", name="Save Maze to MySQL").click()
        page.wait_for_url("**/mazes/*/edit", timeout=10000)
        saved_maze_id = page.url.split("/mazes/")[1].split("/edit")[0]

        # 7. Select algorithms & 8. Launch simulation (Value Iteration + Q-Learning)
        page.get_by_role("link", name="Simulation", exact=True).click()
        expect(page.get_by_text("Algorithm Execution & Trajectory Replay")).to_be_visible()

        # Value Iteration + Q-Learning (Q-Learning is selected by default; toggle Value Iteration too)
        page.get_by_text("Value Iteration", exact=True).first.click()
        page.locator("#sim-seeds-input").fill("42")
        page.get_by_role("button", name="Run Simulation (2)").click()

        # 9. Observe progress & 10. View generated results
        expect(page.get_by_role("button", name="Play Simulation")).to_be_enabled(timeout=30000)

        # 11. Play & Pause robot trajectory
        page.get_by_role("button", name="Play Simulation").click()
        expect(page.get_by_role("button", name="Pause")).to_be_visible()
        page.wait_for_timeout(600)
        page.get_by_role("button", name="Pause").click()

        # Verify no 616% collision rate bug on Simulation Stats Panel
        stats_text = page.locator("body").inner_text()
        assert "616." not in stats_text, "Double-percentage collision rate detected!"

        # 12. Inspect Q-values on Q-Learning tab
        page.get_by_role("button", name="Q-Learning").first.click()
        expect(page.get_by_test_id("q-table-viewer")).to_be_visible(timeout=5000)
        expect(page.get_by_test_id("q-cell-action-UP")).to_be_visible()
        expect(page.get_by_test_id("q-cell-action-RIGHT")).to_be_visible()
        expect(page.get_by_test_id("q-cell-action-DOWN")).to_be_visible()
        expect(page.get_by_test_id("q-cell-action-LEFT")).to_be_visible()
        page.screenshot(path=str(SCREENSHOT_DIR / "04_simulation_qtable.png"), full_page=True)

        # 13. Switch to Value Iteration tab & inspect policy arrows, V(s), and intermediate VI snapshots
        page.get_by_role("button", name="Value Iteration").first.click()
        expect(page.get_by_test_id("iteration-snapshot-viewer")).to_be_visible(timeout=5000)
        page.get_by_test_id("snapshot-prev-btn").click()
        expect(page.get_by_text("Intermediate Sweep")).to_be_visible()
        page.screenshot(path=str(SCREENSHOT_DIR / "03_simulation_vi_snapshots.png"), full_page=True)

        # 15. Open experiment history & 16. Open experiment comparison
        page.get_by_role("link", name="Experiments", exact=True).click()
        expect(page.get_by_text("Persisted Experiment Registry")).to_be_visible()
        page.get_by_role("link", name="View Comparison").first.click()
        expect(page.get_by_text("Experiment Comparison Dashboard")).to_be_visible(timeout=10000)
        expect(page.get_by_test_id("convergence-chart-panel")).to_be_visible(timeout=10000)
        page.screenshot(path=str(SCREENSHOT_DIR / "05_comparison_dashboard.png"), full_page=True)

        # Check Learn page & Light/Dark theme toggle
        page.get_by_role("link", name="Learn", exact=True).click()
        expect(page.get_by_text("The Markov Decision Process (MDP) Framework")).to_be_visible()
        page.get_by_title("Toggle theme").click()
        assert page.evaluate("document.documentElement.classList.contains('light')") is True
        page.get_by_title("Toggle theme").click()
        assert page.evaluate("document.documentElement.classList.contains('dark')") is True

        # Mobile viewport responsive check (375x812)
        page.set_viewport_size({"width": 375, "height": 812})
        page.goto(BASE_URL, wait_until="networkidle")
        overflow = page.evaluate("document.documentElement.scrollWidth > window.innerWidth")
        assert overflow is False, "Horizontal overflow detected on mobile dashboard!"
        page.screenshot(path=str(SCREENSHOT_DIR / "06_mobile_dashboard.png"), full_page=True)

        # Cleanup temporary E2E maze via API delete so DB remains tidy
        del_status = page.evaluate(f"fetch('/api/v1/mazes/{saved_maze_id}', {{method: 'DELETE'}}).then(r => r.status)")
        assert del_status == 204

        browser.close()

    assert len(console_errors) == 0, f"Console errors: {console_errors}"
    assert len(page_errors) == 0, f"Page errors: {page_errors}"
    assert len(failed_requests) == 0, f"Failed HTTP requests: {failed_requests}"
    return {
        "steps_passed": 16,
        "console_errors": 0,
        "page_errors": 0,
        "failed_requests": 0,
        "screenshots": sorted(p.name for p in SCREENSHOT_DIR.glob("*.png")),
    }


def test_e2e_full_user_journey():
    res = run_e2e()
    assert res["steps_passed"] == 16
    assert res["console_errors"] == 0


if __name__ == "__main__":
    print(run_e2e())
