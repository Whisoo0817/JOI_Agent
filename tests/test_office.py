import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from joi_agent.continuity import lookup
from spaces.office import HERE, prepare
from spaces.office.dialogue import OfficeHistory


class DirectTests(unittest.TestCase):
    def test_public_entry_matches_the_demo_and_keeps_host_instructions_local(self):
        with tempfile.TemporaryDirectory() as folder:
            prepare(folder, **json.loads((HERE / "demo.json").read_text()))
            script = """
from joi_agent.session import build
from spaces.office import HERE
from spaces.office.session import build as office
import json

config = json.loads((HERE / 'en.json').read_text())
prompt = config['main'] + "\\nFile list ls()\\n\\n" + config['office'] + (HERE / 'rules.md').read_text()
a = build('office', instructions='Test site')
b = office()
assert a.messages[0]['content'] == prompt + '\\nTest site'
assert b.messages[0]['content'] == prompt
assert a.chat.keywords['tool']['function']['description'] == config['tool']
assert a.budget == 16 and a.chat.keywords['thinking'] and a.chat.keywords['limit'] == 4096
assert a.memory is not b.memory and a.related is not b.related
assert a.time_zone == 'Asia/Seoul'
assert 'Test site' not in build('building').messages[0]['content']
"""
            subprocess.run(
                [sys.executable, "-B", "-c", script],
                env={**os.environ, "JOI_SITE": folder},
                check=True,
            )

    def test_missing_site_never_loads_demo_records(self):
        result = subprocess.run(
            [sys.executable, "-B", "-m", "joi_agent", "--space", "office", "test"],
            env={"PYTHONUTF8": "1"},
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 2)
        self.assertIn("JOI_SITE", result.stderr)
        self.assertNotIn("Traceback", result.stderr)

    def test_prior_refs_are_distinct_and_scoped(self):
        memory = OfficeHistory(
            [{"did": "created", "task": "k", "other": "private"}, {"event": "e"}]
        )
        self.assertIn('"task":"k"', memory.view())
        self.assertIn('"event":"e"', memory.view())
        self.assertNotIn("private", memory.view())
        self.assertIn("work_record", OfficeHistory([{"task": "x" * 750}]).view())
        memory.commit(1, "hello", "ok", [])
        self.assertNotIn('"task":"k"', memory.view())
        self.assertFalse(OfficeHistory().view())

    def test_history_keeps_whole_turns_and_raw_results(self):
        h = OfficeHistory()
        for i in range(1, 7):
            h.commit(
                i,
                str(i),
                "answer",
                [
                    {
                        "source": "api.preview",
                        "result": {
                            "kind": "device",
                            "targets": [str(i)],
                            "observed": {"x": True},
                        },
                    }
                ],
            )
        v = h.view()
        self.assertIn('"omitted":1', v)
        self.assertNotIn('"id":"turn1"', v)
        self.assertNotIn("observed", v)
        self.assertIn(
            "observed", lookup(h.archive(), "get", ["turn1"])["receipts"][0]["result"]
        )
        h.commit(7, "stop", "ok", [])
        self.assertIn('"user":"stop"', h.view())
        h.commit(8, "big", "ok", [{"result": {"targets": ["first", "X" * 2500]}}])
        self.assertNotIn("first", h.view())
        self.assertIn("turn8", h.view())

    def test_modification_and_cancellation_leave_original_evidence_searchable(self):
        history = OfficeHistory()
        receipt = {
            "source": "api.preview",
            "result": {
                "kind": "event",
                "operation": "create",
                "targets": [],
                "changes": {"title": "정산", "start": "2026-11-11T11:00"},
            },
        }
        history.commit(1, "정산 잡자", "11시 초안", [receipt])
        receipt["result"]["changes"]["start"] = "2026-11-11T12:00"
        history.commit(2, "한 시간만 뒤로", "12시 초안", [receipt])
        history.commit(3, "그냥 안 할래", "취소", [])
        self.assertEqual(
            [t["id"] for t in lookup(history.archive(), "search", ["정산"])],
            ["turn1", "turn2"],
        )
        self.assertEqual(
            [
                t["receipts"][0]["result"]["changes"]["start"]
                for t in history.archive()[:2]
            ],
            ["2026-11-11T11:00", "2026-11-11T12:00"],
        )
        self.assertEqual(lookup(history.archive(), "recent", [1])[0]["receipts"], [])
        self.assertIn("그냥 안 할래", history.view())

    def test_no_judge_and_no_cross_session_leak(self):
        pack = json.loads((HERE / "demo.json").read_text())
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            prepare(root, **pack)
            script = """
from spaces.office.session import build
from joi_agent.agent import Conversation
import json
a=build()
assert type(a) is Conversation
links=a.related.suggest({"calls":[["api.context",[]],["read",["ontology/people.json"]],["api.events",[]]]},set())
assert {l["path"].split("/")[-1] for l in links}=={"recent.md","people.md","meetings.md"}
assert any("start와 end" in l["guidance"] for l in links)
assert '종료·장소는 선택' in a.messages[0]['content']
prompts=[]
def chat(messages,tools):
    prompts.append(messages)
    n=len(prompts)
    if n in (1,3):
        code = 'api.preview("message", [api.context().requester], {text:"private"}); new Date("2026-11-09T00:00:00+09:00").getDay()' if n==1 else 'history.get("turn1").receipts[0].result.changes'
        return {"role":"assistant","content":None,"tool_calls":[{"id":str(n),"type":"function","function":{"name":"js","arguments":json.dumps({"code":code})}}]},{}
    return {"role":"assistant","content":"ok"},{}
a.chat=chat
first=a.ask("send")
assert 'review' not in first and first['trace'][0]['value']==1
b=a.ask("next")
assert len(prompts)==4 and b['trace'][0]['value']=={"text":"private"}
for messages in prompts:
    sent = messages[0]['content']
    assert sent.count('Root file index') == 1
    assert "read('ontology/GUIDE.md'), read('api/context.md')" in sent
    assert 'ontology/{GUIDE.md, README.md, channels.json, details.json, devices.json' in sent
    assert 'api/{context.md, states.md, history.md, events.md, tasks.md' in sent
    assert 'environment.md' not in sent and 'balances.md' not in sent
assert 'drafts' in prompts[2][-1]['content']
assert [m['content']for m in a.messages if m['role']=='user']==['send','next']
assert not build().memory.archive()
links=a.related.suggest({"calls":[["api.messages",[]]]},set())
assert any("messages.md" in l["path"] and "preview" in l["guidance"] for l in links)
"""
            subprocess.run(
                [sys.executable, "-B", "-c", script],
                env={**os.environ, "JOI_SITE": folder},
                check=True,
            )

    def test_loading_authorized_data_on_demand(self):
        pack = json.loads((HERE / "demo.json").read_text())
        del pack["data"]["tasks"]
        pack["data"]["on_demand"] = ["tasks"]
        with tempfile.TemporaryDirectory() as folder:
            prepare(folder, **pack)
            script = """
from spaces.office.session import build
from spaces.office import api,write_snapshot
from joi_agent.agent import evaluate
from unittest.mock import Mock
import json
assert evaluate('office','api.tasks()')['needs']=='tasks'
loaded=[]
def load(key):
    loaded.append(key)
    write_snapshot(api.ROOT,{**api._data(),key:[{'title':'demo'}]})
agent=build(load=load)
call={'id':'1','type':'function','function':{'name':'js','arguments':json.dumps({'code':'api.tasks()[0].title'})}}
agent.chat=Mock(side_effect=[({'role':'assistant','tool_calls':[call]},{}),({'role':'assistant','content':'ok'},{})])
result=agent.ask('query')
assert result['trace'][0]['value']=='demo' and loaded==['tasks']
assert 'error' in evaluate('office','api.execute()')
"""
            subprocess.run(
                [sys.executable, "-B", "-c", script],
                env={**os.environ, "JOI_SITE": folder},
                check=True,
            )
