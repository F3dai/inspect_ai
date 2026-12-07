#!/usr/bin/env python3
"""Create or change the benchmark's sandbox files: mutate.py PROFILE KIND STEP."""

import os
import random
import shutil
import sys
from pathlib import Path

WORK = Path("/work")
SOURCE = Path("/usr/local/lib/python3.12")
BIG = WORK / "model.bin"
BIG_SIZE = 256 * 1024 * 1024


def text_files() -> list[Path]:
    return sorted(p for p in (WORK / "src").rglob("*.py") if p.is_file())


def edit(paths: list[Path], step: int) -> None:
    for path in paths:
        with path.open("a") as f:
            f.write(f"\n# edited at step {step}\n")


def main() -> None:
    profile, kind, step = sys.argv[1], sys.argv[2], int(sys.argv[3])
    rng = random.Random(step)
    if profile == "tiny":
        if kind == "initial":
            WORK.mkdir(exist_ok=True)
            for n in range(5):
                (WORK / f"note-{n}.txt").write_text(f"note {n}\n")
        else:
            count = {"small": 1, "moderate": 3, "rewrite": 5}[kind]
            for n in range(count):
                (WORK / f"step-{step}-{n}.txt").write_text("x" * 1024)
    elif profile == "source":
        if kind == "initial" or kind == "rewrite":
            shutil.rmtree(WORK / "src", ignore_errors=True)
            shutil.copytree(
                SOURCE, WORK / "src", ignore=shutil.ignore_patterns("__pycache__")
            )
            if kind == "rewrite":
                edit(text_files(), step)
        else:
            files = text_files()
            count = 3 if kind == "small" else len(files) // 20
            edit(rng.sample(files, count), step)
    elif profile == "bigfile":
        if kind == "initial" or kind == "rewrite":
            with BIG.open("wb") as f:
                for _ in range(BIG_SIZE // (1 << 20)):
                    f.write(os.urandom(1 << 20))
        elif kind == "small":
            with (WORK / "train.log").open("ab") as f:
                f.write(os.urandom(1 << 20))
        else:
            with BIG.open("r+b") as f:
                f.seek(rng.randrange(0, BIG_SIZE - BIG_SIZE // 20))
                f.write(os.urandom(BIG_SIZE // 20))
    else:
        raise SystemExit(f"unknown profile {profile}")


if __name__ == "__main__":
    main()
