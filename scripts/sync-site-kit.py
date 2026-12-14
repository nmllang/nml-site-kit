#!/usr/bin/env python3
from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path


def source_sha(source: Path) -> str:
    try:
        return subprocess.check_output(
            ["git", "-C", str(source), "rev-parse", "HEAD"],
            text=True,
            stderr=subprocess.DEVNULL,
        ).strip()
    except Exception:
        return "unknown"


def sync(source: Path, target: Path, git_sha: str | None = None) -> Path:
    if not (source / "README.md").is_file():
        raise ValueError(f"invalid site-kit source: {source}")
    if target.exists():
        shutil.rmtree(target)
    shutil.copytree(
        source,
        target,
        ignore=shutil.ignore_patterns(".git", "__pycache__", "*.pyc", "node_modules"),
    )
    (target / "SOURCE_SHA").write_text(f"{git_sha or source_sha(source)}\n", encoding="utf-8")
    return target


def main() -> int:
    source = Path(__file__).resolve().parents[1]
    target = Path.cwd() / "site-kit"
    try:
        lock = Path.cwd() / "site-kit.lock"
        if "--local" not in sys.argv:
            expected = lock.read_text().strip()
            if len(expected) != 40 or expected != source_sha(source):
                raise ValueError("site-kit.lock mismatch")
        sync(source, target)
    except (ValueError, OSError) as exc:
        print(f"sync-site-kit: {exc}", file=sys.stderr)
        return 1
    print(f"sync-site-kit: copied {source} -> {target}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
