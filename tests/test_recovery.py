import json
import unittest
from unittest.mock import Mock, patch

from test_loop import batch

from joi_agent.agent import Conversation
from joi_agent.recovery import response_usage


class TestRecovery(unittest.TestCase):
    def test_model_api(self):
        for reason, count, clipped in [
            ("length", 80, True),
            (None, 90, True),
            ("stop", 90, False),
        ]:
            data = {
                "choices": [{"finish_reason": reason, "message": batch("1")}],
                "usage": {"completion_tokens": count},
            }
            _, usage = response_usage(data, 90)
            self.assertEqual(usage.get("finish_reason") == "length", clipped)

    def test_cutoff_skips_tool_and_keeps_evidence(self):
        broken = batch("10")
        broken["reasoning_content"] = "uncommitted"
        model = Mock(
            side_effect=[
                (batch("7"), {}),
                (broken, {"finish_reason": "length"}),
                (batch('recall("obs1")'), {}),
                ({"role": "assistant", "content": "ok"}, {}),
            ]
        )
        finish = Mock(
            return_value=({"role": "assistant", "content": "7을 확인했어요."}, {})
        )
        c = Conversation("building", chat=model, final_chat=finish)
        r = c.ask("결과")
        self.assertEqual(len(r["trace"]), 1)
        self.assertEqual(len(r["usage"]), 3)
        self.assertIn("7", r["answer"])
        self.assertEqual(r["recovery"], "summary")
        prompt, tools = finish.call_args.args
        self.assertFalse(tools)
        self.assertIn('"value": 7', prompt[-1]["content"])
        self.assertNotIn("uncommitted", str(prompt) + str(c.messages))
        self.assertEqual(c.ask("다시")["trace"][0]["value"], 7)
        self.assertEqual(finish.call_count, 1)

    def test_second_cutoff_or_error_never_restarts(self):
        for result in [
            (batch("9"), {}),
            ({"content": "partial"}, {"finish_reason": "length"}),
            ({"content": ""}, {}),
            OSError("down"),
        ]:
            chat = Mock(
                side_effect=[
                    (batch("4"), {}),
                    ({"content": "cut"}, {"finish_reason": "length"}),
                    result,
                ]
            )
            r = Conversation("building", chat=chat, budget=1).ask("질문")
            self.assertEqual((chat.call_count, len(r["trace"])), (3, 1))
            self.assertEqual(r["recovery"], "fallback")
            self.assertIn("한도", r["answer"])

    def test_short_followup_only_preserves_previous_draft(self):
        draft = {
            "kind": "device",
            "targets": ["D"],
            "changes": {"on": False},
            "executed": False,
        }
        chat = Mock(
            side_effect=[
                (batch("x"), {}),
                ({"role": "assistant", "content": "기기 초안"}, {}),
                ({"content": ""}, {"finish_reason": "length"}),
            ]
        )
        c = Conversation("building", chat=chat)
        with patch("joi_agent.agent.evaluate", return_value={"value": draft}):
            c.ask("꺼줘")
        r = c.ask("응")
        self.assertEqual(r["recovery"], "previous")
        self.assertEqual(json.loads(r["answer"].splitlines()[-1]), draft)

    def test_legacy_benchmark(self):
        c = Conversation(
            "building",
            chat=lambda *_: ({"content": ""}, {"finish_reason": "length"}),
            recover_limits=False,
        )
        with self.assertRaisesRegex(RuntimeError, "Empty model response"):
            c.ask("질문")
