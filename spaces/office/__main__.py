"""Interactive conversation against a fictional workspace."""

import json
import os
import sys
import tempfile

from . import HERE, prepare


def main():
    with tempfile.TemporaryDirectory() as root:
        prepare(root, **json.loads((HERE / "demo.json").read_text()))
        os.environ["JOI_SITE"] = root
        from .session import build

        agent = build()
        if sys.argv[1:]:
            for text in sys.argv[1:]:
                print(agent.ask(text)["answer"])
            return
        while True:
            try:
                text = input("office > ").strip()
                if not text:
                    break
                print(agent.ask(text)["answer"])
            except (EOFError, KeyboardInterrupt):
                break


if __name__ == "__main__":
    main()
