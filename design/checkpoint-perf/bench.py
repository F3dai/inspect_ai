"""Checkpoint snapshot benchmark: a solver that changes the sandbox and checkpoints.

No model is called. Each step changes the files under /work (see mutate.py)
and takes a checkpoint, recording how long the agent waited for it. Run by
run_bench.py, which also branches from some of the checkpoints.
"""

import os
import time
from pathlib import Path

from inspect_ai import Task, task
from inspect_ai.dataset import Sample
from inspect_ai.solver import Generate, Solver, TaskState, solver
from inspect_ai.util import (
    ArchiveSnapshots,
    CheckpointConfig,
    Manual,
    ResticSnapshots,
    SandboxSnapshotConfig,
    checkpointer,
    sandbox,
    store,
)

HERE = Path(__file__).parent
STEPS = ["initial", "small", "small", "moderate", "rewrite"]


@solver
def change_and_checkpoint(profile: str) -> Solver:
    async def solve(state: TaskState, generate: Generate) -> TaskState:
        async with checkpointer() as cp:
            step = cp.track("step", lambda: step, 0)
            store().set("entered_at", time.time())
            if cp.attempt == "resume_for_scoring":
                return state
            budget = int(os.environ.get("CHECKPOINT_BENCH_STEPS", len(STEPS)))
            timings: list[dict[str, object]] = store().get("timings", [])
            while step < len(STEPS) and budget > 0:
                kind = STEPS[step]
                result = await sandbox().exec(
                    ["python3", "/opt/bench/mutate.py", profile, kind, str(step)],
                    user="root",
                    timeout=600,
                )
                if not result.success:
                    raise RuntimeError(result.stderr)
                step += 1
                budget -= 1
                start = time.perf_counter()
                await cp.checkpoint()
                timings.append(
                    {"step": step, "kind": kind, "wait_s": time.perf_counter() - start}
                )
                store().set("timings", timings)
        return state

    return solve


@task
def checkpoint_bench(profile: str = "tiny", strategy: str = "restic") -> Task:
    snapshots = ArchiveSnapshots() if strategy == "archive" else ResticSnapshots()
    return Task(
        dataset=[
            Sample(
                id=profile,
                input="benchmark",
                files={"/opt/bench/mutate.py": str(HERE / "mutate.py")},
            )
        ],
        solver=change_and_checkpoint(profile),
        sandbox=("docker", str(HERE / "compose.yaml")),
        checkpoint=CheckpointConfig(
            trigger=Manual(),
            retention="retain",
            max_consecutive_failures=0,
            sandbox_paths={
                "default": SandboxSnapshotConfig(paths=["/work"], strategy=snapshots)
            },
        ),
    )
