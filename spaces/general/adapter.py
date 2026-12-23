"""Only mount authorized hub data and hub documentation."""

from . import HERE, SHARED, hub
from .session import profile
from .site import site_root

ONTOLOGY = site_root("general") / "catalog"

__all__ = ["EXPORTS", "GUIDE", "ONTOLOGY", "PROJECT", "missing_section", "profile"]

PROJECT = (SHARED, HERE / "project")
GUIDE = (HERE / "rules.md").read_text()
missing_section = hub.missing_section


def context():
    """현재 시각 now(KST)."""
    return {"now": hub._data()["context"]["now"]}


EXPORTS = (context, hub.states, hub.history, hub.automations, hub.preview)


def available_reads():
    snapshot = hub._data()
    return set(snapshot) | set(snapshot.get("on_demand", []))


if "environment" in available_reads():
    EXPORTS += (hub.environment,)
