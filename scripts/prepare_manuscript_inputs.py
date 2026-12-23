#!/usr/bin/env python3
"""Populate manuscript build inputs from the verified Post29 archive.

The repository tracks the aggregate summaries, qualification/verification
receipts and 19 core GNN model records. The remaining 2,230 `.gnn.md` records
needed by `make_gnn_matrix_figures.py` live in the verified Post29 archive and
are extracted to `work/_archive_gnn/` (git-ignored) on demand.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
from pathlib import Path
import shutil
import sys
import urllib.request
import zipfile

ROOT = Path(__file__).resolve().parent.parent
ARCHIVE_NAME = "gnn-life-rxinfer-2026.12.17.post29.zip"
ARCHIVE_SHA256 = "1dacc2625d0850c7c05755f1f6006572e956f89d36f8d58f608f4e7b7f0324bd"
DEFAULT_URL = (
    "https://github.com/ActiveInferenceInstitute/gnn-life/releases/download/"
    "v2026.12.23/" + ARCHIVE_NAME
)
EXPECTED_GNN_RECORDS = 2249


def digest(path: Path) -> str:
    h = sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument(
        "--archive",
        type=Path,
        help="Path to the verified Post29 ZIP. If omitted, uses release/ cache or downloads it.",
    )
    ap.add_argument("--url", default=DEFAULT_URL, help="Download URL if no local archive is available.")
    args = ap.parse_args()

    archive = args.archive
    if archive is None:
        cache = ROOT / "release" / ARCHIVE_NAME
        if cache.exists():
            archive = cache
        else:
            cache.parent.mkdir(parents=True, exist_ok=True)
            print(f"downloading {args.url} -> {cache}")
            urllib.request.urlretrieve(args.url, cache)
            archive = cache
    archive = archive.resolve()
    if not archive.exists():
        print(f"archive not found: {archive}", file=sys.stderr)
        return 2
    got = digest(archive)
    if got != ARCHIVE_SHA256:
        print(
            f"archive SHA-256 mismatch: expected {ARCHIVE_SHA256}, got {got}",
            file=sys.stderr,
        )
        return 2
    print(f"archive SHA-256 OK: {got}")

    work = ROOT / "work"
    tracked = {
        p.relative_to(work).as_posix()
        for p in work.rglob("*.gnn.md")
        if "_archive_gnn" not in p.parts
    }
    dest = work / "_archive_gnn"
    dest.mkdir(parents=True, exist_ok=True)
    extracted = 0
    with zipfile.ZipFile(archive) as zf:
        for info in zf.infolist():
            name = info.filename
            if not name.endswith(".gnn.md") or name in tracked:
                continue
            target = dest / name
            target.parent.mkdir(parents=True, exist_ok=True)
            with zf.open(info) as src, target.open("wb") as out:
                shutil.copyfileobj(src, out)
            extracted += 1
    total = len(list(work.rglob("*.gnn.md")))
    print(f"extracted {extracted} archive-only model records; total .gnn.md under work/: {total}")
    if total != EXPECTED_GNN_RECORDS:
        print(
            f"expected {EXPECTED_GNN_RECORDS} .gnn.md records, found {total}",
            file=sys.stderr,
        )
        return 2

    required = [
        ROOT / "work/post26-manuscript/gnn-life-manuscript.tex",
        ROOT / "work/post26/public/clinical/summary.json",
        ROOT / "work/post26/public/phenotype/summary.json",
        ROOT / "work/post27/public/clinical/summary.json",
        ROOT / "work/post27/public/phenotype/summary.json",
        ROOT / "work/post28/public/clinical/summary.json",
        ROOT / "work/post28/public/phenotype/summary.json",
        ROOT / "work/post29/public/clinical/summary.json",
        ROOT / "work/post29/public/phenotype/summary.json",
        ROOT / "outputs/gnn-life-qualification-post29.json",
        ROOT / "outputs/gnn-life-verification-post29.json",
        ROOT / "outputs/gnn-life-handoff-post29.json",
        ROOT / "outputs/gnn-life-coverage-post29.html",
    ]
    missing = [str(p.relative_to(ROOT)) for p in required if not p.exists()]
    if missing:
        print("missing required inputs:\n  " + "\n  ".join(missing), file=sys.stderr)
        return 2
    print("required aggregate inputs present")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
