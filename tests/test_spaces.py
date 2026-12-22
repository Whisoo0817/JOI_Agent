"""Check the public adapter contract in a disposable copy with a new space."""

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class SpaceTests(unittest.TestCase):
    def test_new_package_runs_in_the_host_and_worker_without_registration(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            shutil.copytree(ROOT / "joi_agent", root / "joi_agent")
            space = root / "spaces" / "greenhouse"
            (space / "ontology").mkdir(parents=True)
            shutil.copy(ROOT / "spaces" / "__init__.py", root / "spaces")
            (space / "ontology" / "beds.json").write_text('[{"name":"basil"}]')
            (space / "__init__.py").write_text(
                '''from joi_agent.session import Profile
from joi_agent.continuity import Continuity

def profile():
    return Profile(system_prompt="Plant care", tool_description="Inspect crops",
                   memory_factory=lambda: Continuity(searchable=True), budget=3, time_zone="UTC")

def count():
    """Number of beds."""
    return 1

EXPORTS = (count,)
'''
            )
            other = root / "spaces" / "unrelated"
            other.mkdir()
            (other / "__init__.py").write_text(
                "raise AssertionError('unexpected import')"
            )
            script = """
import json
from joi_agent.agent import evaluate, TOOL
from joi_agent.session import build
from spaces import PLUGINS
assert 'greenhouse' in PLUGINS and 'unrelated' in PLUGINS
for invalid in ('../greenhouse', 'greenhouse.count', 'os', '__init__'):
    try:
        PLUGINS[invalid]
    except KeyError:
        continue
    raise AssertionError(invalid)
agent = build('greenhouse', instructions='Use metric units')
assert agent.messages[0]['content'] == 'Plant care\\nUse metric units'
assert agent.chat.keywords['tool']['function']['description'] == 'Inspect crops'
assert TOOL['function']['description'] != 'Inspect crops'
assert agent.budget == 3 and agent.time_zone == 'UTC'
assert agent.memory is not build('greenhouse').memory
print(json.dumps(evaluate('greenhouse', '[api.count(), read("ontology/beds.json")[0].name]')))
"""
            result = subprocess.run(
                [sys.executable, "-B", "-c", script],
                cwd=root,
                capture_output=True,
                check=False,
                text=True,
                env={"PYTHONUTF8": "1"},
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads(result.stdout)["value"], [1, "basil"])

    def test_index_is_bounded_per_root_and_uses_only_visible_paths(self):
        from types import SimpleNamespace

        from joi_agent.environment import Environment

        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "nodes").mkdir()
            (root / "nodes" / "beds.json").write_text("private contents")
            (root / "hidden.txt").touch()
            adapter = SimpleNamespace(__file__=__file__, ONTOLOGY=root, EXPORTS=())
            index = Environment(adapter).prompt_index()
            self.assertIn("nodes/", index)
            self.assertIn("read('ontology/nodes/beds.json')", index)
            for hidden in (
                "hidden.txt",
                "private contents",
                folder,
                "api/",
                "project/",
            ):
                self.assertNotIn(hidden, index)

            def count():
                """Number of beds."""
                raise AssertionError("An index must never run an adapter")

            for n in range(100):
                (root / f"records-{n}.json").touch()
            adapter.EXPORTS = (count,)
            index = Environment(adapter).prompt_index()
            self.assertIn("ls('ontology/')", index)
            self.assertIn("api/{count.md}", index)
            self.assertNotIn("Number of beds.", index)
            self.assertLess(len(index), 400)

    def test_session_options_and_recovery_are_local(self):
        from unittest.mock import Mock

        from joi_agent.session import Profile, build

        recover = Mock(return_value=("Partial result", "summary"))
        profile = Profile(
            system_prompt="English", recovery=recover, thinking=False, max_tokens=200
        )
        agent = build(
            "building", profile=profile, history=[{"role": "user", "content": "hi"}]
        )
        self.assertFalse(agent.chat.keywords["thinking"])
        self.assertEqual(agent.chat.keywords["limit"], 200)
        agent.chat = Mock(return_value=({}, {"finish_reason": "length"}))
        self.assertEqual(agent.ask("next")["answer"], "Partial result")
        recover.assert_called_once()
        other = build("building")
        self.assertNotEqual(other.messages[0]["content"], "English")
        self.assertEqual(len(other.messages), 1)
        self.assertEqual(other.budget, 16)
