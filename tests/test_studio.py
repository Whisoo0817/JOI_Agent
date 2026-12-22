"""Studio graph contracts and joins using only the mounted files and public APIs."""

import unittest
from pathlib import Path

from joi_agent.agent import Conversation, evaluate
from joi_agent.environment import Environment
from spaces import PLUGINS


class StudioTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.env = Environment(PLUGINS["studio"])
        cls.nodes = {
            Path(p).stem: cls.env.read(p) for p in cls.env.ls("ontology/nodes/")
        }
        cls.edges = {
            Path(p).stem: cls.env.read(p) for p in cls.env.ls("ontology/relations/")
        }

    def test_guide_belongs_to_this_space_and_does_not_inject_records(self):
        prompt = Conversation("studio").messages[0]["content"]
        self.assertIn(PLUGINS["studio"].GUIDE, prompt)
        self.assertNotIn("민준", prompt)
        self.assertNotIn("모래 작업실", prompt)
        # Other packages may require a site supplied by their host.
        self.assertNotIn(
            PLUGINS["studio"].GUIDE, Conversation("building").messages[0]["content"]
        )
        self.assertNotIn("GUIDE.md", self.env.ls())

    def test_guide_example_runs(self):
        code = PLUGINS["studio"].GUIDE.split("```js", 1)[1].split("```", 1)[0]
        result = evaluate("studio", code)
        self.assertCountEqual(result["value"], ["모래 작업실", "파도 회의실"])

    def test_unique_nodes_and_typed_edges(self):
        types = {}
        for kind, nodes in self.nodes.items():
            for node in nodes:
                self.assertEqual(set(node), {"id", "name"})
                self.assertTrue(node["id"] and node["name"])
                self.assertNotIn(node["id"], types)
                types[node["id"]] = kind

        located = {
            kind: "zones"
            for kind in ("seats", "coolers", "sensors", "fixtures", "switches")
        }
        targets = {
            "assigned_to": {"people": "seats"},
            "located_in": {**located, "zones": "rooms", "rooms": "floors"},
            "cools": {"coolers": "zones"},
            "measures": {"sensors": "zones"},
            "controls": {"switches": "fixtures"},
        }
        self.assertEqual(set(self.edges), set(targets))
        for name, edges in self.edges.items():
            with self.subTest(relation=name):
                pairs = {(e["from"], e["to"]) for e in edges}
                self.assertEqual(len(pairs), len(edges))
                sources = [
                    node for node, kind in types.items() if kind in targets[name]
                ]
                self.assertEqual({src for src, _ in pairs}, set(sources))
                if name in ("assigned_to", "located_in", "measures"):
                    self.assertEqual(len(sources), len(edges))
                for src, dst in pairs:
                    if dst is None:
                        self.assertEqual(name, "controls")
                        self.assertEqual(sum(s == src for s, _ in pairs), 1)
                    else:
                        self.assertEqual(types[dst], targets[name][types[src]])

    def test_observation_ids_and_missing_capabilities(self):
        self.assertIn(
            self.env.invoke("api.me", [])["id"], [n["id"] for n in self.nodes["people"]]
        )
        for api, kinds in [
            ("temperatures", ("sensors",)),
            ("power", ("switches", "fixtures", "coolers")),
        ]:
            rows = self.env.invoke("api." + api, [])
            expected = [n["id"] for kind in kinds for n in self.nodes[kind]]
            self.assertCountEqual([r["id"] for r in rows], expected)
        self.assertTrue(
            any(r["celsius"] is None for r in self.env.invoke("api.temperatures", []))
        )
        measured = {e["to"] for e in self.edges["measures"]}
        cooled = {e["to"] for e in self.edges["cools"]}
        self.assertTrue(measured - cooled)
        self.assertTrue({n["id"] for n in self.nodes["zones"]} - measured)

    def test_join_occupant_location_and_devices_in_js(self):
        result = evaluate(
            "studio",
            """
            const edges = kind => read('ontology/relations/' + kind + '.json');
            const seat = edges('assigned_to').find(e => e.from === api.me().id).to;
            const parent = Object.fromEntries(edges('located_in').map(e => [e.from,e.to]));
            const zone = parent[seat], room = parent[zone], floor = parent[room];
            const sources = kind => edges(kind).filter(e => e.to === zone).map(e => e.from);
            const temps = api.temperatures().filter(t => sources('measures').includes(t.id));
            const units = api.power().filter(d => sources('cools').includes(d.id));
            [seat,zone,room,floor,temps.map(t => t.celsius),units.map(d => d.on).sort()]
        """,
        )
        self.assertEqual(result["value"], ["s2", "z2", "r1", "f3", [27], [False, True]])

    def test_shared_fixtures_and_unknown_connections(self):
        result = evaluate(
            "studio",
            """
            const edges = read("ontology/relations/controls.json");
            const targets = id => edges.filter(e => e.from === id).map(e => e.to);
            const lamps = [...targets("w1"), ...targets("w2")];
            [lamps.length, new Set(lamps).size, targets("w3")]
        """,
        )
        self.assertEqual(result["value"], [4, 3, [None]])
        self.assertIn("중앙등", str(self.env.grep("l2", "ontology/nodes/")))

    def test_preview_is_read_only(self):
        before = self.env.invoke("api.power", [])
        result = self.env.invoke("api.preview", [["ac1", "w2", "ac1"], True])
        self.assertEqual(result, {"ids": ["ac1", "w2"], "on": True, "executed": False})
        for ids, on in [([], True), (["ac1", "l2"], False), (["t1"], True)]:
            with self.assertRaises(ValueError):
                self.env.invoke("api.preview", [ids, on])
        with self.assertRaises(TypeError):
            self.env.invoke("api.preview", [["ac1"], 1])
        self.assertEqual(before, self.env.invoke("api.power", []))
