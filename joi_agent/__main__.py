import argparse
import json

from spaces import PLUGINS

from .agent import Conversation, local_chat
from functools import partial

parser = argparse.ArgumentParser()
parser.add_argument("--space", choices=sorted(PLUGINS), default="building")
parser.add_argument("--trace", action="store_true")
parser.add_argument("questions", nargs="*")
args = parser.parse_args()
agent = Conversation(
    args.space,
    chat=partial(local_chat, thinking=True, limit=4096),
    final_chat=local_chat,
    budget=16,
)


def show(question):
    result = agent.ask(question)
    if args.trace:
        for step in result["trace"]:
            print(
                "js>",
                step["code"],
                "\n",
                json.dumps(
                    {k: v for k, v in step.items() if k not in ("code", "calls")},
                    ensure_ascii=False,
                ),
            )
    print(result["answer"])


if args.questions:
    for text in args.questions:
        show(text)
else:
    while True:
        try:
            text = input(f"{args.space} > ").strip()
            if not text:
                break
            show(text)
        except (EOFError, KeyboardInterrupt):
            break
