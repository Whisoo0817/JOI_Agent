"""Office settings shared by the standalone demo and the common entry point."""

import json

from joi_agent.session import Profile
from joi_agent.session import build as build_session

from . import HERE
from .dialogue import OfficeHistory


def _memory():
    from . import api

    return OfficeHistory(api.context().get("work_record") or ())


def profile():
    en = json.loads((HERE / "en.json").read_text())
    return Profile(
        system_prompt=(
            en["main"]
            + "\nFile list ls()\n\n"
            + en["office"]
            + (HERE / "rules.md").read_text()
        ),
        tool_description=en["tool"],
        time_zone="Asia/Seoul",
        memory_factory=_memory,
        links=HERE / "graph.json",
    )


def build(history=(), load=None, *, instructions=""):
    return build_session(
        "office", history=history, load=load, instructions=instructions
    )
