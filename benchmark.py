import argparse
import csv
import json
import os
import statistics
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).parent
LOG_DIR = ROOT / "logs"
RESULTS_DIR = ROOT / "results"
DEFAULT_SCENARIOS = ["add_bug", "empty_list", "two_files"]


def reset_scenarios():
    """Vrati sandbox/ i scenarios/ na commitovano (pokvareno) stanje."""
    subprocess.run(
        ["git", "restore", "--source=HEAD", "--staged", "--worktree",
         "sandbox", "scenarios"],
        cwd=ROOT, check=True,
    )


def newest_log(scenario, after):
    """Najnoviji log tog scenarija nastao posle trenutka 'after'."""
    logs = [p for p in LOG_DIR.glob(f"run_{scenario}_*.jsonl")
            if p.stat().st_mtime >= after]
    return max(logs, key=lambda p: p.stat().st_mtime) if logs else None


def read_summary(log_path):
    """Vrati 'summary' događaj iz loga, ili None ako agent nije stigao do kraja."""
    if log_path is None:
        return None
    lines = log_path.read_text(encoding="utf-8").strip().splitlines()
    if not lines:
        return None
    last = json.loads(lines[-1])
    return last if last.get("event") == "summary" else None


def run_once(scenario, model, timeout):
    reset_scenarios()
    env = {**os.environ, "PYTHONIOENCODING": "utf-8"}
    if model:
        env["GEMINI_MODEL"] = model
    start = time.time()
    try:
        proc = subprocess.run(
            [sys.executable, "agent.py", scenario],
            cwd=ROOT, env=env, capture_output=True,
            text=True, encoding="utf-8", errors="replace", timeout=timeout,
        )
        crashed = proc.returncode != 0
        err = proc.stderr.strip().splitlines()[-1] if crashed and proc.stderr.strip() else ""
    except subprocess.TimeoutExpired:
        crashed, err = True, f"timeout {timeout}s"

    summary = read_summary(newest_log(scenario, start - 1))
    if summary is None:
        return {"scenario": scenario, "outcome": "crash", "tests_green": False,
                "steps": 0, "duration_s": round(time.time() - start, 1),
                "total_tokens": 0, "retries": 0, "tool_errors": 0,
                "note": err[:200]}
    return {**{k: summary.get(k) for k in (
        "scenario", "outcome", "tests_green", "steps", "duration_s",
        "total_tokens", "retries", "tool_errors")}, "note": err[:200]}


def mean(values):
    return round(statistics.mean(values), 1) if values else 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--scenarios", nargs="+", default=DEFAULT_SCENARIOS)
    ap.add_argument("--model", default=None, help="npr. gemini-3.5-flash-lite")
    ap.add_argument("--pause", type=int, default=40, help="sekundi između pokretanja")
    ap.add_argument("--timeout", type=int, default=300)
    args = ap.parse_args()

    model_name = args.model or os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
    rows = []
    try:
        for scenario in args.scenarios:
            for i in range(1, args.runs + 1):
                print(f"[{scenario}] pokretanje {i}/{args.runs} ...", flush=True)
                row = run_once(scenario, args.model, args.timeout)
                row["run"] = i
                rows.append(row)
                print(f"  -> {row['outcome']}, tests_green={row['tests_green']}, "
                      f"koraka={row['steps']}, tokena={row['total_tokens']}"
                      + (f"  ({row['note']})" if row["note"] else ""), flush=True)
                time.sleep(args.pause)
    finally:
        reset_scenarios()  # uvek ostavi pokvareno početno stanje

    # --- tabela po scenariju ---
    table = [
        f"Model: `{model_name}`, pokretanja po scenariju: {args.runs}, "
        f"datum: {datetime.now():%Y-%m-%d}",
        "",
        "| Scenario | Uspeh | API crash | Prosek koraka | Prosek tokena | "
        "Prosek trajanja (s) | Retry | Greške alata |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for scenario in args.scenarios:
        sr = [r for r in rows if r["scenario"] == scenario]
        done = [r for r in sr if r["outcome"] != "crash"]
        ok = [r for r in done if r["tests_green"]]
        table.append(
            f"| {scenario} | {len(ok)}/{len(done)} | {len(sr) - len(done)} | "
            f"{mean([r['steps'] for r in done])} | "
            f"{mean([r['total_tokens'] for r in done])} | "
            f"{mean([r['duration_s'] for r in done])} | "
            f"{sum(r['retries'] for r in sr)} | "
            f"{sum(r['tool_errors'] for r in sr)} |"
        )
    text = "\n".join(table)
    print("\n" + text)

    # --- čuvanje ---
    RESULTS_DIR.mkdir(exist_ok=True)
    stamp = f"{datetime.now():%Y%m%d_%H%M%S}_{model_name}"
    (RESULTS_DIR / f"benchmark_{stamp}.md").write_text(text + "\n", encoding="utf-8")
    fields = ["scenario", "run", "outcome", "tests_green", "steps", "duration_s",
              "total_tokens", "retries", "tool_errors", "note"]
    with (RESULTS_DIR / f"benchmark_{stamp}.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    print(f"\nSačuvano u {RESULTS_DIR}")


if __name__ == "__main__":
    main()