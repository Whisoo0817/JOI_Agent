"""Disk format for one authorized profile per process."""

import json
import os
from pathlib import Path


def write_snapshot(root, data, profile):
    root = Path(root)
    if (root / "profile").read_text() != profile:
        raise ValueError("Cannot refresh a different profile")
    pending = root / "snapshot.tmp"
    pending.write_text(json.dumps(data, ensure_ascii=False, allow_nan=False))
    pending.replace(root / "snapshot.json")


def mount(root, files, catalog, docs, profile):
    root = Path(root)
    for name, collections in (("raw", files), ("catalog", catalog)):
        folder = root / name
        folder.mkdir(mode=0o700)
        for key, rows in collections.items():
            if not key.isidentifier() or not isinstance(rows, list):
                raise ValueError("Expected a named collection")
            lines = [
                json.dumps(
                    r, ensure_ascii=False, separators=(",", ":"), allow_nan=False
                )
                for r in rows
            ]
            (folder / (key + ".json")).write_text("[\n" + ",\n".join(lines) + "\n]\n")
    # Keep the model-facing paths stable across documentation changes.
    for source, target in (
        ("catalog-GUIDE.md", "GUIDE.md"),
        ("catalog-conventions.md", "README.md"),
    ):
        (root / "catalog" / target).write_bytes((docs / source).read_bytes())
    (root / "profile").write_text(profile)


# The worker and adapter use one site for the lifetime of this process.
def active_root():
    root = Path(os.getenv("JOI_SITE", ""))
    if not root.is_absolute():
        raise ValueError("JOI_SITE must be an absolute path")
    return root


def site_root(profile):
    root = active_root()
    if (
        not (root / "profile").is_file()
        or (root / "profile").read_text() != profile
        or not (root / "snapshot.json").is_file()
        or not (root / "catalog/GUIDE.md").is_file()
    ):
        raise ValueError(f"Set JOI_SITE to a prepared {profile} directory.")
    return root
