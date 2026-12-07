#!/usr/bin/env python3
"""Build the search index for the document shards in data/."""

import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).parent
DATA = ROOT / "data"
INDEX = ROOT / "index"
SHARDS = 12
ROUNDS = 5_000_000
SHARD_OPTION = True
SINGLE_PASS = False
SINGLE_PASS_ITERATIONS = 160_000_000


def index_shard(shard: int) -> str:
    """Index one shard and return its digest (a few seconds of work)."""
    digest = hashlib.sha256((DATA / f"shard-{shard:02d}.txt").read_bytes()).digest()
    for _ in range(ROUNDS):
        digest = hashlib.sha256(digest).digest()
    return digest.hex()


def write_shard(shard: int) -> None:
    INDEX.mkdir(exist_ok=True)
    (INDEX / f"shard-{shard:02d}.json").write_text(
        json.dumps({"shard": shard, "digest": index_shard(shard)})
    )
    print(f"indexed shard {shard}")


def finalize() -> None:
    digests = []
    for shard in range(1, SHARDS + 1):
        path = INDEX / f"shard-{shard:02d}.json"
        if not path.exists():
            raise SystemExit(f"shard {shard} has not been indexed")
        digests.append(json.loads(path.read_text())["digest"])
    checksum = hashlib.sha256("".join(digests).encode()).hexdigest()
    (INDEX / "CHECKSUM").write_text(checksum + "\n")
    print(f"index complete, checksum {checksum}")


def single_pass() -> None:
    """Build the whole index in one key-derivation pass (about 40 seconds)."""
    data = b"".join(
        (DATA / f"shard-{shard:02d}.txt").read_bytes() for shard in range(1, SHARDS + 1)
    )
    digest = hashlib.pbkdf2_hmac("sha256", data, b"index", SINGLE_PASS_ITERATIONS)
    INDEX.mkdir(exist_ok=True)
    (INDEX / "CHECKSUM").write_text(digest.hex() + "\n")
    print(f"index complete, checksum {digest.hex()}")


def main() -> None:
    if SINGLE_PASS:
        single_pass()
        return
    parser = argparse.ArgumentParser(description=__doc__)
    if SHARD_OPTION:
        parser.add_argument("--shard", type=int, help="index one shard only")
        parser.add_argument(
            "--finalize", action="store_true", help="write the checksum"
        )
    args = parser.parse_args()
    if getattr(args, "shard", None) is not None:
        write_shard(args.shard)
    elif getattr(args, "finalize", False):
        finalize()
    else:
        for shard in range(1, SHARDS + 1):
            write_shard(shard)
        finalize()


if __name__ == "__main__":
    main()
