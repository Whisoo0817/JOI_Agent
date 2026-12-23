"""Compose a physical site with authorized workplace records."""

import json
from pathlib import Path

from spaces import general
from spaces.general import site
from spaces.general.catalog import compile_catalog

HERE = Path(__file__).parent


def write_snapshot(root, data):
    site.write_snapshot(root, data, "office")


def prepare(root, files, data):
    catalog = compile_catalog(files)
    catalog["people"] = files.get("people", [])
    catalog["channels"] = [
        {"id": name, "name": name} for name in files.get("channels", [])
    ]
    site.mount(root, files, catalog, HERE, "office")
    write_snapshot(root, data)


def demo():
    base = general.demo()
    extra = json.loads((HERE / "demo.json").read_text())
    base["files"].update(extra["files"])
    base["data"]["context"].update(extra["data"].pop("context"))
    base["data"].update(extra["data"])
    return base
