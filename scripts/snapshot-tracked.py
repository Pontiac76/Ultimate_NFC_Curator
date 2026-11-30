#!/usr/bin/env python3
"""Create a pre-commit/pre-merge snapshot zip of tracked repository files.

Only files currently tracked by git and present in the working tree are added.
Untracked files, ignored files, and tracked files deleted from the working tree
are intentionally excluded.
"""

from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
import zipfile
from datetime import datetime
from pathlib import Path


def git(args: list[str], *, text: bool = True) -> str:
    return subprocess.check_output(["git", *args], text=text)


def safe_name(value: str) -> str:
    value = value.strip() or "detached"
    value = re.sub(r"[^A-Za-z0-9._-]+", "-", value)
    value = value.strip(".-") or "detached"
    return value[:80]


def repo_root() -> Path:
    return Path(git(["rev-parse", "--show-toplevel"]).strip())


def branch_name() -> str:
    name = git(["branch", "--show-current"]).strip()
    if name:
        return name
    return git(["rev-parse", "--short", "HEAD"]).strip()


def tracked_existing_files(root: Path) -> list[Path]:
    raw = subprocess.check_output(["git", "ls-files", "-z"], cwd=root)
    files: list[Path] = []
    for item in raw.split(b"\0"):
        if not item:
            continue
        rel = Path(os.fsdecode(item))
        full = root / rel
        if full.is_file():
            files.append(rel)
    return sorted(files, key=lambda p: p.as_posix().lower())


def main() -> int:
    ap = argparse.ArgumentParser(description="Zip tracked existing git files for a recoverable branch snapshot.")
    ap.add_argument("--out-dir", default="git_snapshots", help="output directory, ignored by git by default")
    ap.add_argument("--dry-run", action="store_true", help="list what would be archived without writing zip")
    args = ap.parse_args()

    root = repo_root()
    branch = safe_name(branch_name())
    stamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    out_dir = root / args.out_dir
    zip_path = out_dir / f"{branch}-{stamp}.zip"
    files = tracked_existing_files(root)

    if args.dry_run:
        print(f"Would snapshot {len(files)} tracked existing file(s) to {zip_path}")
        for rel in files:
            print(rel.as_posix())
        return 0

    out_dir.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for rel in files:
            zf.write(root / rel, rel.as_posix())

    print(f"Snapshot written: {zip_path}")
    print(f"Files archived: {len(files)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
