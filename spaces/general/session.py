"""Hub-only conversation settings."""

from joi_agent.session import Profile
from joi_agent.session import build as build_session

from . import HERE
from .dialogue import PreviewHistory


def profile():
    return Profile(
        time_zone="Asia/Seoul",
        memory_factory=PreviewHistory,
        links=HERE / "graph.json",
    )


def build(history=(), load=None, *, instructions=""):
    return build_session(
        "general", history=history, load=load, instructions=instructions
    )
