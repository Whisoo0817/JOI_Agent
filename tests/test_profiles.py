"""Exercise both profiles through the real worker, without a model or a hub."""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from spaces import general, office


def run(profile, root, code, *, check=True):
    script = """
import json, sys
from joi_agent.session import build
from joi_agent.agent import evaluate

name = sys.argv[1]
agent = build(name)
result = evaluate(name, sys.stdin.read(), capture=agent.memory.capture)
print(json.dumps(dict(result=result, files=agent.environment.ls(),
                      links=agent.related.suggest(result,set()),
                      prompt=agent.messages[0]['content'] + agent.memory.view())))
"""
    proc = subprocess.run(
        [sys.executable, "-B", "-c", script, profile],
        env={**os.environ, "JOI_SITE": str(root)},
        input=code,
        text=True,
        capture_output=True,
        check=False,
    )
    if not check:
        return proc
    if proc.returncode:
        raise AssertionError(proc.stderr)
    return json.loads(proc.stdout)


class ProfileTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.pack = office.demo()
        self.pack["files"]["people"].append({"id": "private-person"})
        self.pack["files"]["channels"].append("private-room")
        self.pack["data"]["context"]["work_record"] = [{"task": "private-task"}]
        self.pack["data"]["on_demand"] = ["tasks", "balances"]
        for mod in general, office:
            root = self.root / mod.HERE.name
            root.mkdir()
            mod.prepare(root, **self.pack)

    def query(self, profile, code):
        return run(profile, self.root / profile, code)

    def test_same_physical_space_and_preview(self):
        code = """
const p = read('ontology/places.json').find(p=>p.id==='w')
const s = read('ontology/sensors.json').find(s=>s.space===p.id)
const scene = require('project/examples/hub.js').scenes().find(x=>x.spaceIds.includes(p.id))
;[p.lighting,s.sensorIdsByPriority,scene.id,
  api.preview('device',p.lighting.primary,{on:true}),
  api.preview('scenario',[scene.id],{run:true})]
"""
        a, b = [self.query(name, code) for name in ("general", "office")]
        self.assertEqual(a["result"], b["result"])
        lighting, sensors, scene, light, meeting = a["result"]["value"]
        self.assertEqual(
            (lighting["primary"], sensors, scene), (["fw"], [["gw"]], "G19")
        )
        self.assertEqual(light["targets"], ["fw"])
        self.assertFalse(light["executed"] or meeting["saved"])
        self.assertTrue(all(x["path"] in a["files"] for x in a["links"]))

    def test_no_office_data_or_actions_in_general(self):
        response = self.query(
            "general",
            """[Object.keys(api),api.context(),grep("private-"),typeof history]""",
        )
        keys, context, hits, history = response["result"]["value"]
        self.assertEqual(
            set(keys), {"states", "history", "context", "preview", "automations"}
        )
        self.assertEqual(set(context), {"now"})
        self.assertEqual((hits, history), ([], "undefined"))
        source = json.dumps(
            {k: v for k, v in response.items() if k != "result"}
        ) + "".join(
            p.read_text() for p in (self.root / "general").rglob("*") if p.is_file()
        )
        for word in (
            "private-",
            "people.json",
            "channels.json",
            "records.js",
            "events.md",
            "work_record",
            "office.js",
            "slack_messages",
        ):
            self.assertNotIn(word, source)
        for code in (
            "api.tasks()",
            "api.preview('event',[],{title:'x'})",
            "read('ontology/people.json')",
            "require('project/src/records.js')",
        ):
            self.assertIn("error", self.query("general", code)["result"])
        for a, b in (("general", "office"), ("office", "general")):
            proc = run(a, self.root / b, "ls()", check=False)
            self.assertNotEqual(proc.returncode, 0)
            self.assertIn("JOI_SITE", proc.stderr)

    def test_office_joins_calendar_to_the_same_room(self):
        result = self.query(
            "office",
            """
const events=api.events()
const me=api.context().requester
const first=events.filter(e=>e.attendees.includes(me)).sort((a,b)=>a.start.localeCompare(b.start))[0]
const room=require('project/src/assets.js').match(read('ontology/places.json'),first.place)[0]
;[first.key,room.id,room.lighting.primary,api.context().work_record]
""",
        )
        self.assertEqual(
            result["result"]["value"], ["V4", "q", ["fq"], [{"task": "private-task"}]]
        )
        self.assertTrue(
            any(link["path"].endswith("meetings.md") for link in result["links"])
        )

    def test_general_runs_with_only_hub_input(self):
        general.prepare(self.root, **general.demo())
        self.assertTrue(
            run("general", self.root, "api.states().length")["result"]["value"]
        )
        general.write_snapshot(self.root, self.pack["data"])
        self.assertNotIn("private-", (self.root / "snapshot.json").read_text())

    def test_foreign_refresh_rejected(self):
        for profile, other in [(general, "office"), (office, "general")]:
            with self.assertRaisesRegex(ValueError, "different profile"):
                profile.write_snapshot(self.root / other, self.pack["data"])

    def test_shared_file_cannot_be_shadowed(self):
        from types import SimpleNamespace

        from joi_agent.environment import Environment

        extra = self.root / "extra"
        (extra / "knowledge").mkdir(parents=True)
        (extra / "knowledge" / "lighting.md").write_text("collision")
        plugin = SimpleNamespace(
            __file__=__file__,
            ONTOLOGY=self.root / "general" / "catalog",
            PROJECT=(general.SHARED, extra),
            EXPORTS=(),
        )
        with self.assertRaisesRegex(ValueError, "Duplicate mounted file"):
            Environment(plugin)
