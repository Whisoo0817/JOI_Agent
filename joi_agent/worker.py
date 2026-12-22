"""Short-lived process for a local mock space. No host shell or general file API."""

import json
import sys
from pathlib import Path

import quickjs

from spaces import PLUGINS

from .environment import Environment

MAX_RESULT = 6000


def execute(space, code, observations=None, ref=None, archive=None, capture=()):
    env = Environment(PLUGINS[space])
    observations = observations or {}
    calls = []
    receipts = []

    def dispatch(name, encoded):
        if len(calls) >= 64:
            return '{"ok":false,"error":"Too many calls"}'
        try:
            if not isinstance(name, str) or len(name) > 100 or len(encoded) > 8192:
                raise ValueError("Invalid call")
            args = json.loads(encoded)
            if not isinstance(args, list):
                raise TypeError("Expected positional arguments")
            calls.append([name, args])
            if archive is not None and name.startswith("history."):
                from .continuity import lookup

                return json.dumps(
                    {"ok": True, "data": lookup(archive, name[8:], args)},
                    ensure_ascii=False,
                )
            if name == "recall":
                if (
                    len(args) != 1
                    or not isinstance(args[0], str)
                    or args[0] not in observations
                ):
                    raise ValueError(
                        "사용할 수 없는 과거 출력입니다. 최근 ref나 도구 이력을 확인하세요."
                    )
                return json.dumps({"ok": True, "data": observations[args[0]]})
            value = env.invoke(name, args)
            if name in capture:
                receipts.append({"source": name, "result": value})
            return json.dumps({"ok": True, "data": value}, ensure_ascii=False)
        except (ValueError, TypeError, KeyError, IndexError) as exc:
            return json.dumps({"ok": False, "error": str(exc)[:240]})

    ctx = quickjs.Context()
    ctx.set_memory_limit(24 * 1024 * 1024)
    ctx.set_max_stack_size(512 * 1024)
    ctx.add_callable("__dispatch", dispatch)
    bootstrap = Path(__file__).with_name("runtime.js").read_text()
    finish = ctx.eval(
        bootstrap
        + "(__dispatch,"
        + json.dumps(list(env.functions))
        + ","
        + json.dumps(archive is not None)
        + ")"
    )
    if env.has_project:
        ctx.eval(Path(__file__).with_name("modules.js").read_text())
    try:
        value = ctx.eval(code)
        raw = finish(value)
        if len(raw) > MAX_RESULT:
            return {
                **({"receipts": receipts} if receipts else {}),
                "truncated": True,
                "sample": raw[:600],
                "hint": "앞부분만 표시됨. 원본을 JS로 필터링하거나 집계하세요.",
                "calls": calls,
            }
        result = {"value": json.loads(raw), "calls": calls}
        if receipts:
            result["receipts"] = receipts
        if ref:
            result["reuse_js"] = finish(None, ref)
        return result
    except (quickjs.JSException, ValueError, RecursionError) as exc:
        return {
            "error": str(exc)[:450],
            "calls": calls,
            **({"receipts": receipts} if receipts else {}),
        }


if __name__ == "__main__":
    request = json.load(sys.stdin)
    result = execute(**request)
    needed = getattr(PLUGINS[request["space"]], "missing_section", None)
    if needed and (section := needed()):
        result = {
            "error": "Snapshot section unavailable",
            "needs": section,
            "calls": [],
        }
    print(json.dumps(result))
