"""Logical, temporal, evidence and documentation invariants of Trait DAGs."""

from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
import unittest

from phenotype.dependencies import (
    append_course,
    assignment_graph,
    events_graph,
    compile_graph,
    entity_quality_graph,
    packet_graph,
    topology,
    validate,
)
from phenotype.dependencies.course import document_graph
from phenotype.dependencies.ledger import summary


DOMAIN = Path(__file__).resolve().parents[1]


def load(name):
    return json.loads((DOMAIN / f"phenotype/fixtures/{name}.json").read_bytes())


def feature(term, status="present", src="e1", label="1"):
    return {"id": label, "term_id": term, "status": status, "evidence_ids": [src]}


class DependencyTests(unittest.TestCase):
    def test_every_node_edge_and_field(self):
        for source, vertices, edges, multiparent in [
            ("hp", 19254, 23800, 3850),
            ("dpo", 250, 307, 54),
        ]:
            graph = topology(source)
            spec = compile_graph(source, mode="closures")
            ids = [n["id"] for n in spec["nodes"]]
            self.assertEqual(len(ids), vertices)
            self.assertEqual(sum(len(p) for p in graph.values()), edges)
            self.assertEqual(sum(len(p) > 1 for p in graph.values()), multiparent)
            for n in spec["nodes"]:
                self.assertEqual(sorted(ids[j] for j in n["parents"]), graph[n["id"]])
        counts = summary()
        self.assertEqual(
            counts["groups"],
            {
                "ontology_variable": 80504,
                "parent_relation": 115308,
                "descriptor_field": 302,
                "cross_ontology_relation": 16833,
            },
        )
        self.assertEqual(counts["roles"]["hard_implication"], 24107)

    def test_diamond_and_hard_evidence(self):
        for src, child, vertices in [
            ("hp", "HP:0000008", 7),
            ("dpo", "FBcv:0000006", 6),
        ]:
            graph = compile_graph(src, queries=[], evidence={child: [0, 1]})
            self.assertEqual(len(graph["nodes"]), vertices)
            self.assertEqual(graph["nodes"][-1]["likelihood"], [0, 1])
            self.assertEqual(len(graph["nodes"][-1]["parents"]), 2)

    def test_malformed_graph_and_unsupported_queries(self):
        graph = compile_graph("hp", queries=["HP:0000008"])
        for patch in [
            {"p": float("inf")},
            {"p": True},
            {"likelihood": [0, 0]},
            {"likelihood": [1, -0.1]},
            {"parents": [2, 2]},
            {"parents": [-1]},
            {"parents": [len(graph["nodes"])]},
            {"id": graph["nodes"][0]["id"]},
        ]:
            invalid = deepcopy(graph)
            invalid["nodes"][-1].update(patch)
            with self.assertRaises(ValueError):
                validate(invalid)
        with self.assertRaises(ValueError):
            compile_graph("hp", queries=["FBcv:0000006"])
        with self.assertRaises(ValueError):
            compile_graph("hp", queries=["HP:0000008"], parameters={"HP:0000008": 0.9})

    def test_report_entailment_and_unknown_states(self):
        data = load("human")
        data["findings"] = [
            feature("HP:0000008"),
            feature("HP:0012243", label="2"),
            feature("HP:0000008", src="e2", label="3") | {"derived": True},
            feature("HP:0000008", status="uncertain", label="4"),
            feature("UNKNOWN:999", label="5"),
        ]
        spec, audit = packet_graph(data)
        self.assertEqual(len(audit["selected"]), 1)
        self.assertEqual(len(audit["ignored"]), 3)
        self.assertAlmostEqual(spec["nodes"][-1]["likelihood"][0], 1 / 9)
        data["findings"][1]["status"] = "excluded"
        spec, audit = packet_graph(data)
        self.assertEqual(audit["withheld"], [["e1"]])
        self.assertFalse(audit["selected"])
        self.assertTrue(all(n["likelihood"] == [1, 1] for n in spec["nodes"]))
        data["findings"][0]["status"] = "excluded"
        _, audit = packet_graph(data)
        self.assertEqual(audit["selected"][0]["term"], "HP:0012243")

    def test_shared_source_bridge_and_disjoint_sources(self):
        data = load("human")
        data["findings"] = [
            feature("HP:0000008"),
            feature("HP:0001250", label="2", src="e2"),
            feature("HP:0000008", label="3") | {"evidence_ids": ["e1", "e2"]},
        ]
        _, audit = packet_graph(data)
        self.assertEqual(audit["withheld"], [["e1", "e2"]])
        data["findings"].pop()
        _, audit = packet_graph(data)
        self.assertEqual(len(audit["selected"]), 2)

    def test_entity_quality_isolation(self):
        a, b = load("ant"), load("bee")
        graph = entity_quality_graph([a, b])
        self.assertEqual(len(graph["nodes"]), 6)
        self.assertTrue(all(j >= 3 for n in graph["nodes"][3:] for j in n["parents"]))
        a["findings"][0]["entity_quality"]["quality_id"] = "PATO:UNKNOWN"
        with self.assertRaises(ValueError):
            entity_quality_graph([a, b])
        with self.assertRaises(ValueError):
            entity_quality_graph([load("human")])

    def test_packet_context_and_clock(self):
        data = json.loads((DOMAIN / "fixtures/phenopacket.json").read_bytes())
        row = data["phenotypicFeatures"][0]
        row.update(
            {
                "excluded": False,
                "onset": {"age": {"iso8601duration": "P12M"}},
                "resolution": {"age": {"iso8601duration": "P7Y"}},
                "severity": {"id": "HP:0012826"},
            }
        )
        spec, audit = document_graph(data)
        self.assertEqual([c["observed_level"] for c in audit["channels"]], [2, 1, 2])
        self.assertFalse(audit["issues"])
        duplicate = deepcopy(row)
        data["phenotypicFeatures"].append(duplicate)
        same, _ = document_graph(data)
        self.assertEqual(same["nodes"], spec["nodes"])
        duplicate["severity"] = {"id": "HP:0012827"}
        _, audit = document_graph(data)
        self.assertTrue(audit["issues"])
        self.assertFalse(audit["channels"])
        data["phenotypicFeatures"].pop()
        row["resolution"]["age"]["iso8601duration"] = "P11M"
        with self.assertRaisesRegex(ValueError, "precede"):
            document_graph(data)
        row["resolution"] = {"timestamp": "2017-01-01T00:00:00Z"}
        _, audit = document_graph(data)
        self.assertTrue(audit["issues"])

    def test_course_and_cli(self):
        graph = compile_graph("hp", queries=["HP:0001363"])
        expanded = append_course(graph, "HP:0001363")
        self.assertEqual(len(expanded["nodes"]), len(graph["nodes"]) + 7)
        data = subprocess.check_output(
            [
                sys.executable,
                "-B",
                "-m",
                "phenotype.dependencies",
                "graph",
                "hp",
                "--query",
                "HP:0001363",
            ],
            cwd=DOMAIN,
        )
        self.assertEqual(json.loads(data), {"kind": "traits", "spec": graph})

    def test_annotation_disjointness_and_coverage(self):
        spec = assignment_graph(
            ["hp", "dpo", "hao", "pato", "upheno"], mode="approximate"
        )
        self.assertEqual(len(spec["nodes"]), 41940)
        self.assertEqual(sum(len(n["parents"]) for n in spec["nodes"]), 90122)
        names = [n["id"].split(":")[0] for n in spec["nodes"]]
        for n in spec["nodes"]:
            self.assertTrue(
                all(names[p] == n["id"].split(":")[0] for p in n["parents"])
            )
        with self.assertRaises(ValueError):
            assignment_graph(["hp"], evidence={"HP:0001363": [0.1, 0.9]})

    def test_dated_revision_isolation(self):
        common = {"subject_id": "synthetic-1", "taxon_id": "NCBITaxon:9606"}

        def day(i):
            return f"2026-01-{i:02d}T00:00:00Z"

        first = common | {
            "id": "exam-1",
            "term_id": "HP:0001252",
            "channel": "phenotype",
            "event_id": "a",
            "status": "present",
            "evidence_ids": ["a"],
            "effective_at": day(1),
            "recorded_at": day(1),
        }
        second = first | {
            "id": "exam-2",
            "event_id": "b",
            "status": "excluded",
            "evidence_ids": ["b"],
            "effective_at": day(2),
            "recorded_at": day(2),
        }
        amendment = second | {
            "id": "update",
            "supersedes": "exam-2",
            "status": "present",
            "recorded_at": day(3),
        }
        later = first | {"id": "late", "recorded_at": day(4)}
        record = first | {
            "id": "other",
            "channel": "record",
            "event_id": "c",
            "evidence_ids": ["c"],
        }
        packet = common | {
            "schema_version": 2,
            "findings": [first, second, amendment, later, record],
        }
        before, previous = events_graph(packet, asof=day(2))
        after, audit = events_graph(packet, asof=day(4))
        self.assertEqual(len(audit["windows"]), 2)
        self.assertIn("update", previous["ignored"])
        self.assertIn("exam-2", audit["ignored"])
        self.assertIn("late", audit["ignored"])
        self.assertEqual(audit["outside"], {"other": "record_channel"})

        def daily(g):
            return [
                n["likelihood"] for n in g["nodes"] if n["id"].startswith("HP:0001252@")
            ]

        self.assertEqual(daily(before)[0], daily(after)[0])
        self.assertNotEqual(daily(before)[1], daily(after)[1])
        with self.assertRaises(ValueError):
            events_graph(packet, asof="2025-01-01T00:00:00Z")
