"""Prepare one authorized Office snapshot per process."""

import json
from pathlib import Path

from .catalog import compile_catalog

HERE = Path(__file__).parent


def write_snapshot(root, data):
    root = Path(root)
    pending = root / "snapshot.tmp"
    pending.write_text(json.dumps(data, ensure_ascii=False, allow_nan=False))
    pending.replace(root / "snapshot.json")


def prepare(root, files, data):
    root = Path(root)
    for name, collections in (("raw", files), ("catalog", compile_catalog(files))):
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
        (root / "catalog" / target).write_bytes((HERE / source).read_bytes())
    write_snapshot(root, data)
