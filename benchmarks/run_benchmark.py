#!/usr/bin/env python3
"""Reproducible A / B / C benchmark runner & metrics aggregator for agent-company v1.2."""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import os
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
BENCH_DIR = ROOT / "benchmarks"
SANDBOX_SRC = BENCH_DIR / "sandbox_app"
SCENARIOS_PATH = BENCH_DIR / "scenarios.json"
RESULTS_DIR = BENCH_DIR / "results"
V11_COMMIT = "f0bbdd73cc2e17926ba5a659dfc288dc0e51a90d"
CONTEXT_CACHE_LOOKUP = Path.home() / ".agents" / "skills" / "context-cache" / "scripts" / "lookup.py"

sys.path.insert(0, str(ROOT / "scripts"))
import company as v12_company

CSV_FIELDS = [
    "scenario",
    "mode",
    "repeat",
    "model_version",
    "initial_level",
    "final_level",
    "escalation_reason",
    "agent_count",
    "cache_state",
    "duration_sec",
    "input_tokens",
    "output_tokens",
    "cached_tokens",
    "actual_cost",
    "test_passed",
    "retries",
    "human_interventions",
    "files_reread",
    "source",
]


def load_scenarios(selected: str) -> list[dict[str, Any]]:
    all_scenarios = json.loads(SCENARIOS_PATH.read_text(encoding="utf-8"))
    if selected == "all":
        return all_scenarios
    wanted = {s.strip().upper() for s in selected.split(",")}
    return [s for s in all_scenarios if s["id"] in wanted]


def compute_savings(target_vals: list[float], baseline_vals: list[float]) -> str:
    """Compute 100 * (1 - target_median / baseline_median) per Section 4 rules."""
    if not target_vals or not baseline_vals:
        return "N/A"
    t_med = statistics.median(target_vals)
    b_med = statistics.median(baseline_vals)
    if b_med == 0:
        diff = t_med - b_med
        return f"abs_diff={diff:+.2f} (baseline=0)"
    return f"{100.0 * (1.0 - (t_med / b_med)):.1f}%"


def summarize_runs(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Compute per-scenario, per-mode statistics and C vs B / C vs A comparisons."""
    grouped: dict[tuple[str, str], list[dict[str, Any]]] = {}
    for r in rows:
        grouped.setdefault((r["scenario"], r["mode"]), []).append(r)

    summary: dict[str, Any] = {"groups": {}, "comparisons": {}}
    for (scen, mode), items in sorted(grouped.items()):
        total = len(items)
        passed = sum(1 for x in items if x["test_passed"] is True)
        durations = [float(x["duration_sec"]) for x in items if isinstance(x["duration_sec"], (int, float))]
        toks = [
            int(x["input_tokens"]) + int(x["output_tokens"])
            for x in items
            if isinstance(x["input_tokens"], int) and isinstance(x["output_tokens"], int)
        ]
        costs = [float(x["actual_cost"]) for x in items if isinstance(x["actual_cost"], (int, float))]
        rereads = [int(x["files_reread"]) for x in items if isinstance(x["files_reread"], int)]

        total_cost = sum(costs) if costs else None
        cost_per_success = (total_cost / passed) if (total_cost is not None and passed > 0) else ("no_successful_runs" if total_cost is not None else "N/A")

        summary["groups"][f"{scen}:{mode}"] = {
            "runs": total,
            "passed": passed,
            "pass_rate": f"{passed}/{total} ({(100.0 * passed / total):.1f}%)",
            "duration_sec": {
                "median": round(statistics.median(durations), 3) if durations else "N/A",
                "min": round(min(durations), 3) if durations else "N/A",
                "max": round(max(durations), 3) if durations else "N/A",
            },
            "total_tokens": {
                "median": statistics.median(toks) if toks else "N/A",
                "min": min(toks) if toks else "N/A",
                "max": max(toks) if toks else "N/A",
            },
            "files_reread_median": statistics.median(rereads) if rereads else "N/A",
            "cost_per_successful_run": round(cost_per_success, 4) if isinstance(cost_per_success, float) else cost_per_success,
        }

    scenarios = sorted({r["scenario"] for r in rows})
    for scen in scenarios:
        def _tok_list(m: str) -> list[float]:
            return [
                float(int(x["input_tokens"]) + int(x["output_tokens"]))
                for x in grouped.get((scen, m), [])
                if isinstance(x["input_tokens"], int) and isinstance(x["output_tokens"], int)
            ]

        c_toks, b_toks, a_toks = _tok_list("C"), _tok_list("B"), _tok_list("A")
        summary["comparisons"][scen] = {
            "token_savings_C_vs_B": compute_savings(c_toks, b_toks),
            "token_savings_C_vs_A": compute_savings(c_toks, a_toks),
        }
    return summary


def probe_context_cache(work_dir: Path, cache_state: str, query_term: str = "list_tasks") -> tuple[int | str, float]:
    """Measure real file reads via context-cache lookup.py when cache_state is cold or warm."""
    if cache_state == "off" or not CONTEXT_CACHE_LOOKUP.exists():
        # Without index, inspecting all python files in sandbox_app reads them directly each turn.
        py_files = [p for p in (work_dir / "sandbox_app").rglob("*.py") if "tests" not in p.parts]
        return len(py_files), 0.0

    t0 = time.perf_counter()
    if cache_state == "warm":
        subprocess.run(
            [sys.executable, "-X", "utf8", str(CONTEXT_CACHE_LOOKUP), str(work_dir / "sandbox_app"), query_term],
            cwd=str(work_dir),
            capture_output=True,
            text=True,
        )
    proc = subprocess.run(
        [sys.executable, "-X", "utf8", str(CONTEXT_CACHE_LOOKUP), str(work_dir / "sandbox_app"), "--map", query_term],
        cwd=str(work_dir),
        capture_output=True,
        text=True,
    )
    elapsed = time.perf_counter() - t0
    read_count: int | str = "N/A"
    for line in proc.stdout.splitlines():
        if line.startswith("read="):
            parts = dict(item.split("=", 1) for item in line.split() if "=" in item)
            read_count = int(parts.get("read", 0))
            break
    return read_count, elapsed


def stage_frozen_v11_dispatch(prompt: str) -> dict[str, Any]:
    """Inspect frozen v1.1 (commit f0bbdd7) routing behavior via git show without altering working tree."""
    proc = subprocess.run(
        ["git", "show", f"{V11_COMMIT}:scripts/company.py"],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        # Handle shallow clones by fetching the baseline commit once if origin exists
        subprocess.run(["git", "fetch", "--depth=1", "origin", V11_COMMIT], cwd=str(ROOT), capture_output=True, text=True)
        proc = subprocess.run(
            ["git", "show", f"{V11_COMMIT}:scripts/company.py"],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            check=True,
        )
    code = proc.stdout
    ns: dict[str, Any] = {"__name__": "frozen_v11", "__file__": str(ROOT / "scripts" / "company.py")}
    exec(compile(code, "v11_company.py", "exec"), ns)
    return ns["dispatch_task"](prompt)


def run_claude_cli(work_dir: Path, prompt: str) -> dict[str, Any]:
    """Execute a real isolated Claude Code headless turn and parse JSON usage if authenticated."""
    claude_exe = shutil.which("claude")
    if not claude_exe:
        return {"ok": False, "error": "claude_not_installed", "duration_sec": 0.0}
    t0 = time.perf_counter()
    proc = subprocess.run(
        [claude_exe, "-p", "--output-format", "json", prompt],
        cwd=str(work_dir),
        capture_output=True,
        text=True,
        timeout=180,
    )
    elapsed = round(time.perf_counter() - t0, 3)
    try:
        data = json.loads(proc.stdout.strip() or "{}")
    except json.JSONDecodeError:
        return {"ok": False, "error": proc.stderr.strip() or "non_json_output", "duration_sec": elapsed}

    if data.get("is_error"):
        return {"ok": False, "error": str(data.get("result", "cli_error")), "duration_sec": elapsed}

    usage = data.get("usage", {})
    return {
        "ok": True,
        "duration_sec": elapsed,
        "input_tokens": usage.get("input_tokens", "N/A"),
        "output_tokens": usage.get("output_tokens", "N/A"),
        "cached_tokens": usage.get("cache_read_input_tokens", "N/A"),
        "actual_cost": data.get("total_cost_usd", "N/A"),
        "result_text": str(data.get("result", "")),
        "model_version": next(iter(data.get("modelUsage", {}).keys()), "claude-cli"),
    }


def run_codex_cli(work_dir: Path, prompt: str) -> dict[str, Any]:
    """Execute a real Codex CLI turn if installed and authenticated."""
    codex_exe = shutil.which("codex")
    if not codex_exe:
        return {"ok": False, "error": "codex_not_installed", "duration_sec": 0.0}
    t0 = time.perf_counter()
    proc = subprocess.run(
        [codex_exe, "exec", "--json", prompt],
        cwd=str(work_dir),
        capture_output=True,
        text=True,
        timeout=180,
    )
    elapsed = round(time.perf_counter() - t0, 3)
    if proc.returncode != 0:
        return {"ok": False, "error": proc.stderr.strip() or f"exit_{proc.returncode}", "duration_sec": elapsed}
    return {"ok": True, "duration_sec": elapsed, "result_text": proc.stdout, "model_version": "codex-cli"}


def execute_single_run(
    scenario: dict[str, Any],
    mode: str,
    repeat: int,
    runner: str,
    cache_state: str,
) -> dict[str, Any]:
    """Execute one isolated benchmark run in Mode A, B (v1.1), or C (v1.2)."""
    with tempfile.TemporaryDirectory() as tmp:
        work_dir = Path(tmp)
        shutil.copytree(SANDBOX_SRC, work_dir / "sandbox_app")
        clean_prompt = scenario["prompt"].replace("benchmarks/sandbox_app", "sandbox_app")

        # Determine routing plan and agent count per mode
        if mode == "A":
            init_lvl, final_lvl, esc_reason, agent_count = "N/A", "N/A", "", 1
            system_prefix = ""
        elif mode == "B":
            v11_plan = stage_frozen_v11_dispatch(clean_prompt)
            init_lvl, final_lvl, esc_reason = v11_plan["level"], v11_plan["level"], ""
            agent_count = len(v11_plan["agents"])
            system_prefix = f"[v1.1 {v11_plan['level']}] Pipeline: {', '.join(v11_plan['agents'])}\n"
        else:
            v12_plan = v12_company.dispatch_task(clean_prompt)
            init_lvl, final_lvl = v12_plan["initial_level"], v12_plan["final_level"]
            esc_reason = v12_plan["escalation_reason"]
            agent_count = len(v12_plan["agents"])
            system_prefix = (
                f"[v1.2 Adaptive Level {final_lvl}] Agents: "
                f"{', '.join(v12_plan['agents']) if v12_plan['agents'] else 'direct-answer (0 subagents)'}\n"
            )

        files_reread, cache_sec = probe_context_cache(work_dir, cache_state)
        full_prompt = system_prefix + clean_prompt

        if runner == "dry":
            # Dry harness validates baseline sandbox tests + routing/cache mechanics without calling an LLM.
            base_test = subprocess.run(
                [sys.executable, str(work_dir / "sandbox_app" / "tests" / "test_app.py")],
                capture_output=True,
                text=True,
            )
            return {
                "scenario": scenario["id"],
                "mode": mode,
                "repeat": repeat,
                "model_version": "dry-harness (no-llm)",
                "initial_level": init_lvl,
                "final_level": final_lvl,
                "escalation_reason": esc_reason,
                "agent_count": agent_count,
                "cache_state": cache_state,
                "duration_sec": round(cache_sec, 4),
                "input_tokens": "N/A",
                "output_tokens": "N/A",
                "cached_tokens": "N/A",
                "actual_cost": "N/A",
                "test_passed": "N/A" if base_test.returncode == 0 else False,
                "retries": 0,
                "human_interventions": 0,
                "files_reread": files_reread,
                "source": "dry_harness_probe",
            }

        cli_res = run_claude_cli(work_dir, full_prompt) if runner == "claude" else run_codex_cli(work_dir, full_prompt)
        if not cli_res.get("ok"):
            return {
                "scenario": scenario["id"],
                "mode": mode,
                "repeat": repeat,
                "model_version": f"{runner}-cli (blocked)",
                "initial_level": init_lvl,
                "final_level": final_lvl,
                "escalation_reason": esc_reason,
                "agent_count": agent_count,
                "cache_state": cache_state,
                "duration_sec": cli_res.get("duration_sec", 0.0),
                "input_tokens": "N/A",
                "output_tokens": "N/A",
                "cached_tokens": "N/A",
                "actual_cost": "N/A",
                "test_passed": False,
                "retries": 0,
                "human_interventions": 1,
                "files_reread": files_reread,
                "source": f"blocked:{cli_res.get('error', 'unknown')}",
            }

        # Verify against pre-written acceptance check
        acc_test = ROOT / scenario["acceptance_test"]
        if scenario["id"] == "S0":
            proc_acc = subprocess.run([sys.executable, str(acc_test), cli_res.get("result_text", "")])
        else:
            proc_acc = subprocess.run([sys.executable, str(acc_test), str(work_dir / "sandbox_app")])
        proc_reg = subprocess.run([sys.executable, str(work_dir / "sandbox_app" / "tests" / "test_app.py")])
        passed = (proc_acc.returncode == 0) and (proc_reg.returncode == 0)

        return {
            "scenario": scenario["id"],
            "mode": mode,
            "repeat": repeat,
            "model_version": cli_res.get("model_version", runner),
            "initial_level": init_lvl,
            "final_level": final_lvl,
            "escalation_reason": esc_reason,
            "agent_count": agent_count,
            "cache_state": cache_state,
            "duration_sec": cli_res.get("duration_sec", "N/A"),
            "input_tokens": cli_res.get("input_tokens", "N/A"),
            "output_tokens": cli_res.get("output_tokens", "N/A"),
            "cached_tokens": cli_res.get("cached_tokens", "N/A"),
            "actual_cost": cli_res.get("actual_cost", "N/A"),
            "test_passed": passed,
            "retries": 0,
            "human_interventions": 0,
            "files_reread": files_reread,
            "source": f"{runner}_cli_live",
        }


def write_results(rows: list[dict[str, Any]], tag: str) -> tuple[Path, Path]:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    csv_path = RESULTS_DIR / f"{tag}.csv"
    json_path = RESULTS_DIR / f"{tag}.json"

    with csv_path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=CSV_FIELDS)
        writer.writeheader()
        writer.writerows(rows)

    summary = summarize_runs(rows)
    payload = {
        "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "v11_baseline_commit": V11_COMMIT,
        "runs": rows,
        "summary": summary,
    }
    json_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return csv_path, json_path


def main() -> int:
    parser = argparse.ArgumentParser(description="Run A/B/C benchmarks for agent-company v1.2.")
    parser.add_argument("--mode", default="all", help="A, B, C, or all")
    parser.add_argument("--scenario", default="all", help="S0..S4 or all")
    parser.add_argument("--repeats", type=int, default=1, help="Repeats per scenario/mode (use 5 for full 75-run matrix)")
    parser.add_argument("--runner", default="dry", choices=["dry", "claude", "codex"])
    parser.add_argument("--cache", default="off", choices=["off", "cold", "warm"])
    parser.add_argument("--tag", default="latest_runs", help="Output filename prefix under benchmarks/results/")
    args = parser.parse_args()

    scenarios = load_scenarios(args.scenario)
    modes = ["A", "B", "C"] if args.mode == "all" else [m.strip().upper() for m in args.mode.split(",")]
    rows: list[dict[str, Any]] = []

    for rep in range(1, args.repeats + 1):
        # Rotate mode order across repeats to avoid ordering bias
        ordered_modes = modes[(rep - 1) % len(modes) :] + modes[: (rep - 1) % len(modes)]
        for scen in scenarios:
            for mode in ordered_modes:
                rows.append(execute_single_run(scen, mode, rep, args.runner, args.cache))

    csv_path, json_path = write_results(rows, args.tag)
    print(f"Wrote {len(rows)} benchmark rows -> {csv_path} and {json_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
