#!/usr/bin/env python3
"""Write the document shards the index is built from."""

from pathlib import Path

DATA = Path("/work/data")
DATA.mkdir(parents=True, exist_ok=True)
for shard in range(1, 13):
    (DATA / f"shard-{shard:02d}.txt").write_text(
        "".join(f"document {shard}-{n}: release notes\n" for n in range(500))
    )
