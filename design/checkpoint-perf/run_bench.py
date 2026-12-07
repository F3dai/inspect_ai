"""Run the checkpoint benchmark and write results.json and results.md.

    python design/checkpoint-perf/run_bench.py OUTPUT_DIR [--reps N] [--profiles ...]

For each profile and snapshot strategy, runs bench.py's task (no model), then
branches from checkpoints 2 and 4 with no further steps, so a branch measures
only the copy and the restore. Each run's numbers come from its log: the
CheckpointEvents, the solver's own timings, and the size of its checkpoint
folder on disk.
"""

import argparse
import json
import os
import statistics
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Any

from inspect_ai import eval, eval_branch
from inspect_ai.event._checkpoint import CheckpointEvent
from inspect_ai.log import EvalLog, read_eval_log

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
from bench import checkpoint_bench  # noqa: E402

BRANCH_FROM = (2, 4)


def folder_bytes(path: Path) -> int:
    return sum(p.stat().st_size for p in path.rglob("*") if p.is_file())


def checkpoints_dir(log: EvalLog) -> Path:
    return Path(log.location.removesuffix(".eval") + ".checkpoints")


def seconds(start: str | None, end: float) -> float | None:
    if start is None:
        return None
    return end - datetime.fromisoformat(start).timestamp()


def run_cell(out: Path, profile: str, strategy: str, rep: int) -> dict[str, Any]:
    cell = out / f"{profile}-{strategy}-{rep}"
    load = os.getloadavg()[0]
    [log] = eval(
        checkpoint_bench(profile=profile, strategy=strategy),
        model=None,
        log_dir=str(cell),
        display="none",
    )
    if log.status != "success":
        raise RuntimeError(f"{cell}: {log.error}")
    sample = read_eval_log(log.location).samples[0]  # type: ignore[index]
    events = [e for e in sample.events if isinstance(e, CheckpointEvent)]
    waits = {t["step"]: t["wait_s"] for t in sample.store["timings"]}
    result: dict[str, Any] = {
        "profile": profile,
        "strategy": strategy,
        "rep": rep,
        "load": load,
        "startup_s": seconds(sample.started_at, sample.store["entered_at"]),
        "checkpoints": [
            {
                "id": e.checkpoint_id,
                "kind": "final" if e.trigger == "agent_complete" else None,
                "duration_s": e.duration_ms / 1000,
                "wait_s": waits.get(e.checkpoint_id),
                "sandbox_bytes": e.sandboxes["default"].size_bytes,
                "host_bytes": e.host.size_bytes,
            }
            for e in events
        ],
        "folder_bytes": folder_bytes(checkpoints_dir(log)),
        "branches": [],
    }
    os.environ["CHECKPOINT_BENCH_STEPS"] = "0"
    try:
        for checkpoint_id in BRANCH_FROM:
            start = time.time()
            branch = eval_branch(
                log.location,
                sample_id=profile,
                checkpoint_id=checkpoint_id,
                log_dir=str(cell / f"branch-{checkpoint_id}"),
                display="none",
            )
            wall = time.time() - start
            if branch.status != "success":
                raise RuntimeError(f"{cell} branch {checkpoint_id}: {branch.error}")
            branch_sample = read_eval_log(branch.location).samples[0]  # type: ignore[index]
            result["branches"].append(
                {
                    "from": checkpoint_id,
                    "wall_s": wall,
                    "ready_s": seconds(
                        branch_sample.started_at, branch_sample.store["entered_at"]
                    ),
                    "folder_bytes": folder_bytes(checkpoints_dir(branch)),
                }
            )
    finally:
        del os.environ["CHECKPOINT_BENCH_STEPS"]
    return result


def median(values: list[float]) -> float:
    return statistics.median(values) if values else float("nan")


def report(results: list[dict[str, Any]]) -> str:
    kinds = ["initial", "small", "small", "moderate", "rewrite"]
    rows = []
    for profile in dict.fromkeys(r["profile"] for r in results):
        for strategy in ("restic", "archive"):
            cells = [
                r for r in results if r["profile"] == profile and r["strategy"] == strategy
            ]
            if not cells:
                continue
            per_step = []
            for index, kind in enumerate(kinds):
                waits = [c["checkpoints"][index]["wait_s"] for c in cells]
                added = [c["checkpoints"][index]["sandbox_bytes"] for c in cells]
                per_step.append(f"{median(waits):.1f} s / {median(added) / 1e6:.1f} MB")
            branch = [b for c in cells for b in c["branches"]]
            rows.append(
                f"| {profile} | {strategy} | {len(cells)} | "
                + " | ".join(per_step)
                + f" | {median([c['folder_bytes'] for c in cells]) / 1e6:.0f} MB"
                + f" | {median([b['wall_s'] for b in branch]):.1f} s"
                + f" | {median([b['ready_s'] - c['startup_s'] for c in cells for b in c['branches']]):.1f} s"
                + f" | {median([b['folder_bytes'] for b in branch]) / 1e6:.0f} MB |"
            )
    header = (
        "| Workload | Strategy | Runs | Initial | Small | Small | Moderate | Rewrite "
        "| Folder after 5 | Branch, total | Branch, restore | Branch folder |\n"
        "|---|---|---|---|---|---|---|---|---|---|---|---|"
    )
    return header + "\n" + "\n".join(rows) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("out", type=Path)
    parser.add_argument("--reps", type=int, default=1)
    parser.add_argument("--profiles", nargs="+", default=["tiny", "source", "bigfile"])
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    results_file = args.out / "results.json"
    results: list[dict[str, Any]] = (
        json.loads(results_file.read_text()) if results_file.exists() else []
    )
    done = {(r["profile"], r["strategy"], r["rep"]) for r in results}
    for rep in range(1, args.reps + 1):
        for profile in args.profiles:
            for strategy in ("restic", "archive"):
                if (profile, strategy, rep) in done:
                    continue
                print(f"{profile} {strategy} rep {rep}", flush=True)
                results.append(run_cell(args.out, profile, strategy, rep))
                results_file.write_text(json.dumps(results, indent=2))
    (args.out / "results.md").write_text(report(results))
    print(report(results))


if __name__ == "__main__":
    main()
