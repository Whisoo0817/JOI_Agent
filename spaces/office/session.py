"""The Office profile uses the common JS loop with linked guidance and turn history."""

import json
from functools import partial
from . import HERE, adapter, api
from .dialogue import OfficeHistory
from spaces import PLUGINS
from joi_agent.agent import TOOL, Conversation, local_chat
from joi_agent.environment import Environment
from joi_agent.related import Related


def build(history=(), load=None):
    PLUGINS["office"] = adapter
    memory = OfficeHistory(api.context().get("work_record") or ())
    related = Related(Environment(adapter), HERE / "graph.json", guidance=True)
    en = json.loads((HERE / "en.json").read_text())
    tool = {**TOOL, "function": dict(TOOL["function"], description=en["tool"])}
    agent = Conversation(
        "office",
        chat=partial(local_chat, thinking=True, limit=4096, tool=tool),
        final_chat=local_chat,
        budget=16,
        related=related,
        memory=memory,
        time_zone="Asia/Seoul",
        history=history,
        load=load,
    )
    agent.messages[0]["content"] = (
        en["main"]
        + "\nFile list ls()\n\n"
        + en["office"]
        + (HERE / "rules.md").read_text()
    )
    return agent
