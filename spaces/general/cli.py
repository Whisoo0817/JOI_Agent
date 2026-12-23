"""Interactive conversation against a fictional workspace."""

import os
import sys
import tempfile

from joi_agent.session import build


def run_demo(space, demo, prepare):
    with tempfile.TemporaryDirectory() as root:
        prepare(root, **demo())
        os.environ["JOI_SITE"] = root
        agent = build(space)
        if sys.argv[1:]:
            for text in sys.argv[1:]:
                print(agent.ask(text)["answer"])
            return
        while True:
            try:
                text = input(f"{space} > ").strip()
                if not text:
                    break
                print(agent.ask(text)["answer"])
            except (EOFError, KeyboardInterrupt):
                break
