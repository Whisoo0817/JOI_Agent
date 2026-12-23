"""Scripted model replies, real JS workers and synthetic spaces only."""

import json
import unittest
from unittest.mock import patch

from joi_agent.agent import MAX_OBSERVATIONS, Conversation, evaluate


def batch(*codes):
    return {
        "role": "assistant",
        "content": None,
        "tool_calls": [
            {
                "id": str(i),
                "type": "function",
                "function": {"name": "js", "arguments": json.dumps({"code": code})},
            }
            for i, code in enumerate(codes)
        ],
    }


def scripted(*replies, space="building", **options):
    sequence = iter(replies)
    prompts = []

    def chat(messages, enabled):
        prompts.append((messages.copy(), enabled))
        reply = next(sequence)
        if isinstance(reply, str):
            reply = {"role": "assistant", "content": reply}
        return reply, {}

    return Conversation(space, chat=chat, **options), prompts


def outputs(messages):
    return [
        (m["tool_call_id"], json.loads(m["content"]))
        for m in messages
        if m["role"] == "tool"
    ]


class LoopTests(unittest.TestCase):
    def test_mounted_paths_appear_once_per_request_even_with_custom_instructions(self):
        agent, prompts = scripted(
            batch("ls()"), "ok", "again", system_prompt="Custom", instructions="Site"
        )
        agent.ask("first")
        agent.ask("next")
        for messages, _ in prompts:
            prompt = messages[0]["content"]
            self.assertTrue(prompt.startswith("Custom\nSite\n"))
            self.assertEqual(prompt.count("Root file index"), 1)
            self.assertIn("read('ontology/zones.json')", prompt)
            self.assertIn("read('api/meters.md')", prompt)
            self.assertNotIn("project/", prompt)
        self.assertEqual(agent.messages[0]["content"], "Custom\nSite")

    def test_recovery_only_for_errors_or_repeated_code_and_output_this_turn(self):
        agent, prompts = scripted(
            batch("missing()", "({})", "Object()"),
            batch("({})"),
            "완료",
            batch("({})"),
            "다시",
        )
        trace = agent.ask("확인")["trace"]
        agent.ask("한 번 더")
        replies = [r for _, r in outputs(agent.messages)]
        self.assertEqual(
            ["recovery" in r for r in replies], [True, False, False, True, False]
        )
        self.assertIn("ls()", replies[0]["recovery"])
        self.assertEqual([s["value"] for s in trace[1:]], [{}, {}, {}])
        self.assertTrue(all("recovery" not in s for s in trace))
        self.assertEqual(len(prompts), 5)

    def test_recovery_compares_output_without_call_metadata(self):
        agent, _ = scripted(batch("query()", "query()", "query()"), "완료")
        results = [
            {"value": 1, "calls": []},
            {"value": 2, "calls": []},
            {"value": 1, "calls": [["ls", []]]},
        ]
        with patch("joi_agent.agent.evaluate", side_effect=results):
            agent.ask("조회")
        self.assertEqual(
            ["recovery" in r for _, r in outputs(agent.messages)], [False, False, True]
        )

    def test_budget_mid_batch_and_next_turn(self):
        agent, prompts = scripted(
            batch("1"),
            batch("2", "3", "4"),
            "두 개만 확인했습니다.",
            batch("5"),
            "다시 확인했습니다.",
            budget=2,
        )
        with patch("joi_agent.agent.evaluate", wraps=evaluate) as run:
            turn = agent.ask("찾아줘")
            self.assertEqual(run.call_count, 2)
        self.assertEqual([s["value"] for s in turn["trace"]], [1, 2])
        replies = outputs(agent.messages)
        self.assertEqual([i for i, _ in replies], ["0", "0", "1", "2"])
        self.assertTrue(all(r["turn"] == 1 for _, r in replies))
        self.assertTrue(
            all(r["skipped"] and "한도" in r["error"] for _, r in replies[-2:])
        )
        self.assertEqual(agent.ask("다시")["trace"][0]["value"], 5)
        self.assertEqual(
            [enabled for _, enabled in prompts], [True, True, False, True, True]
        )
        self.assertEqual(
            [m["content"] for m in prompts[3][0] if m["role"] == "user"],
            ["턴 1\n찾아줘", "턴 2\n다시"],
        )

    def test_errors_across_batches_stop_at_three_consecutive(self):
        first = batch("bad()", "1", "bad()")
        first["tool_calls"][2]["function"]["arguments"] = "{"
        agent, prompts = scripted(
            first, batch("bad()", "bad()", "4"), "일부만 확인했습니다."
        )
        with patch("joi_agent.agent.evaluate", wraps=evaluate) as run:
            trace = agent.ask("조회")["trace"]
            self.assertEqual(run.call_count, 4)
        self.assertEqual(["error" in s for s in trace], [True, False, True, True, True])
        self.assertFalse(prompts[-1][1])
        skipped = outputs(prompts[-1][0])[-1][1]
        self.assertTrue(skipped["skipped"])
        self.assertNotIn("recovery", skipped)
        self.assertIn("3회", skipped["error"])

    def test_recall_across_turns_is_a_copy(self):
        agent, prompts = scripted(
            batch("api.meters()"),
            "목록",
            batch('recall("obs1").pop()', 'recall("obs1").length'),
            "세 곳",
        )
        first = agent.ask("목록")["trace"][0]
        self.assertEqual(
            outputs(agent.messages)[0][1],
            {
                "turn": 1,
                "ref": "obs1",
                "value": first["value"],
                "reuse_js": 'recall("obs1")',
            },
        )
        first["value"].clear()
        second = agent.ask("몇 곳?")["trace"]
        self.assertEqual(second[1]["calls"], [["recall", ["obs1"]]])
        self.assertEqual(second[1]["value"], 3)
        self.assertEqual(second[1]["ref"], "obs3")
        self.assertEqual([r["turn"] for _, r in outputs(agent.messages)], [1, 2, 2])
        for (messages, _), turn in zip(prompts, [1, 1, 2, 2], strict=True):
            users = [m["content"] for m in messages if m["role"] == "user"]
            self.assertEqual(users, ["턴 1\n목록", "턴 2\n몇 곳?"][:turn])
        # Every prompt continues the one before, so the server can reuse its prefix cache.
        for (before, _), (after, _) in zip(prompts, prompts[1:]):
            self.assertEqual(after[: len(before)], before)
        self.assertEqual(
            [m["content"] for m in agent.messages if m["role"] == "user"],
            ["목록", "몇 곳?"],
        )

    def test_only_full_values_receive_refs_and_print_shape_is_preserved(self):
        agent, _ = scripted(
            batch('recall("obs1")', '"a".repeat(6001)', "print(JSON.stringify([1,2]))"),
            batch(
                'recall("obs1")',
                'JSON.parse(recall("obs1")[0]).length',
                "null",
                'recall("obs4")',
            ),
            "완료",
        )
        steps = agent.ask("형식")["trace"]
        self.assertIn("error", steps[0])
        self.assertTrue(steps[1]["truncated"])
        self.assertEqual(
            [s.get("ref") for s in steps],
            [None, None, "obs1", "obs2", "obs3", "obs4", "obs5"],
        )
        self.assertEqual(steps[3]["value"], ["[1,2]"])
        self.assertEqual(steps[4]["value"], 2)
        self.assertIsNone(steps[6]["value"])
        self.assertTrue(
            all("reuse_js" not in r for _, r in outputs(agent.messages)[:2])
        )

    def test_reuse_expressions_follow_actual_print_arguments(self):
        codes = [
            "if (false) print(1); [[1,2]]",
            "const emit = print; emit([1,2])",
            "console.log(JSON.stringify([1,2]))",
            "print('[1,2] extra')",
            "print([1,2], [3])",
        ]
        agent, _ = scripted(batch(*codes), "기록")
        trace = agent.ask("확인")["trace"]
        expressions = [r["reuse_js"] for _, r in outputs(agent.messages)]
        self.assertEqual(
            expressions,
            [
                'recall("obs1")',
                'recall("obs2")[0]',
                'JSON.parse(recall("obs3")[0])',
                'recall("obs4")[0]',
                'recall("obs5")',
            ],
        )
        for step in trace:
            self.assertEqual(
                step,
                {
                    "code": step["code"],
                    "ref": step["ref"],
                    **evaluate("building", step["code"]),
                },
            )
        self.assertEqual(trace[0]["value"], trace[1]["value"])
        agent.chat = scripted(batch("[" + ",".join(expressions) + "]"), "결과")[0].chat
        reused = agent.ask("재사용")["trace"][0]["value"]
        self.assertEqual(
            reused, [[[1, 2]], [1, 2], [1, 2], "[1,2] extra", [[1, 2], [3]]]
        )

    def test_old_refs_expire_and_are_never_reassigned(self):
        agent, _ = scripted(
            batch(*map(str, range(MAX_OBSERVATIONS))),
            "저장",
            batch("99", 'recall("obs1")', 'recall("obs2")'),
            "완료",
        )
        agent.ask("기록")
        new, expired, retained = agent.ask("다음")["trace"]
        self.assertEqual(new["ref"], f"obs{MAX_OBSERVATIONS + 1}")
        self.assertIn("error", expired)
        self.assertEqual(retained["value"], 1)

    def test_conversation_and_history_boundaries(self):
        agent, _ = scripted(batch("1"), "저장")
        agent.ask("이전")
        for space in ("building", "studio"):
            other, _ = scripted(
                batch('recall("obs1")'),
                "없음",
                space=space,
                history=agent.messages[1:2],
            )
            self.assertIn("error", other.ask("확인")["trace"][0])
            for message in (agent.messages[2], agent.messages[3]):
                with self.assertRaises(ValueError):
                    Conversation(space, history=[message])
        with self.assertRaises(AttributeError):
            agent.space = "studio"

    def test_failed_turn_leaves_messages_and_observations_unchanged(self):
        agent, _ = scripted(
            batch("1"),
            "저장",
            batch("2"),
            "",
            batch('recall("obs2")', 'recall("obs1")'),
            "완료",
        )
        agent.ask("이전")
        history = agent.messages.copy()
        with self.assertRaises(RuntimeError):
            agent.ask("중단")
        self.assertEqual(history, agent.messages)
        missing, previous = agent.ask("재시도")["trace"]
        self.assertIn("error", missing)
        self.assertEqual((previous["value"], previous["ref"]), (1, "obs2"))
