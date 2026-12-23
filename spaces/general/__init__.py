"""Build a hub-only view of an authorized site, including on refresh."""

import json
from pathlib import Path

from . import site
from .catalog import compile_catalog

HERE = Path(__file__).parent
SHARED = HERE / "shared"
COLLECTIONS = ("places", "devices", "sensors", "scenarios", "relations")
READS = ("states", "history", "automations", "environment")


def write_snapshot(root, data):
    snapshot = {key: data[key] for key in READS if key in data}
    snapshot["context"] = {"now": data["context"]["now"]}
    snapshot["on_demand"] = [key for key in data.get("on_demand", []) if key in READS]
    site.write_snapshot(root, snapshot, "general")


def prepare(root, files, data):
    physical = {k: files[k] for k in COLLECTIONS if k in files}
    site.mount(root, physical, compile_catalog(physical), HERE, "general")
    write_snapshot(root, data)


def demo():
    return json.loads((HERE / "demo.json").read_text())
