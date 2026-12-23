"""Qualification of versioned phenotype inventories and field-level adapters."""

from collections import Counter
from copy import deepcopy
from math import isclose
import json
from pathlib import Path
import subprocess
import sys
import unittest

from phenotype.probability import (
    direct_phenotype_parents,
    iter_cases,
    iter_document_cases,
    iter_packet_cases,
    load_inventory,
    subclass_case,
)

FIXTURE = Path(__file__).resolve().parents[1] / "phenotype/fixtures/human.json"


class ProbabilityTests(unittest.TestCase):
    def test_exhaustive_ledger_and_stochastic_support(self):
        data = load_inventory()
        entries = list(iter_cases())
        self.assertEqual(len({row["id"] for row in entries}), len(entries))
        families = Counter(row["family"] for row in entries)
        self.assertEqual(
            families,
            {
                "categorical": 61535,
                "deterministic": 36162,
                "gamma_poisson": 54,
                "gaussian": 3,
                "lognormal": 1,
            },
        )
        expected_terms = {
            "hp": 20606,
            "dpo": 257,
            "hao": 2596,
            "pato": 2847,
            "upheno": 54198,
        }
        self.assertEqual(
            {key: len(part["terms"]) for key, part in data["ontologies"].items()},
            expected_terms,
        )
        fields = sum(
            len(message["fields"]) for message in data["schema"]["messages"].values()
        )
        self.assertEqual(fields, 302)
        for row in entries:
            if row["family"] != "categorical":
                continue
            self.assertTrue(isclose(sum(row["prior"]), 1))
            self.assertTrue(
                all(isclose(sum(column), 1) for column in zip(*row["likelihood"]))
            )
            self.assertTrue(
                all(len(cell) == len(row["prior"]) for cell in row["likelihood"])
            )
            self.assertTrue(
                all(0 <= o < len(row["likelihood"]) for o in row["observations"])
            )

    def test_packet_duplicate_disposition_and_unknown_terms(self):
        packet = json.loads(FIXTURE.read_text())
        original = packet["findings"][0]
        packet["findings"].append(original | {"id": "copy"})
        packet["findings"].append(
            original | {"id": "unknown", "term_id": "EXAMPLE:Unknown"}
        )
        packet["findings"].append(
            original | {"id": "second", "term_id": "HP:0001250", "status": "uncertain"}
        )
        result = {
            row["metadata"]["term"]: row
            for row in iter_packet_cases(packet)
            if row["metadata"].get("role") == "trait_presence"
        }
        self.assertEqual(result[original["term_id"]]["observations"], [0])
        self.assertEqual(
            result[original["term_id"]]["metadata"]["evidence_ids"],
            original["evidence_ids"],
        )
        self.assertEqual(
            result[original["term_id"]]["metadata"]["repeated_evidence_ids"],
            original["evidence_ids"],
        )
        self.assertEqual(result["EXAMPLE:Unknown"]["family"], "unsupported")
        self.assertEqual(result["HP:0001250"]["observations"], [2])

    def test_document_occurrences_choice_and_units(self):
        document = {
            "id": "synthetic",
            "subject": {"dateOfBirth": "2000-01-02T00:00:00Z", "sex": "FEMALE"},
            "phenotypicFeatures": [
                {
                    "type": {"id": "HP:0001363"},
                    "excluded": False,
                    "severity": {"id": "HP:0012826"},
                    "onset": {"age": {"iso8601duration": "P2Y3M"}},
                }
            ],
            "measurements": [
                {
                    "value": {"quantity": {"value": 2.75, "unit": {"id": "UCUM:cm"}}},
                }
            ],
            "futureExtension": {"a/b": True},
        }
        rows = list(iter_document_cases(document))
        self.assertEqual(len({row["id"] for row in rows}), len(rows))
        profiles = {row["metadata"].get("role") for row in rows}
        self.assertTrue(
            {
                "ordinal_severity",
                "reported_measurement",
                "reported_event_timestamp",
                "positive_duration_component",
                "mutually_exclusive_wire_alternative",
            }
            <= profiles
        )
        temporal = next(
            row
            for row in rows
            if row["metadata"].get("role") == "reported_event_timestamp"
        )
        self.assertEqual(temporal["observations"], [1.0])
        measurement = next(
            row for row in rows if row["metadata"].get("role") == "reported_measurement"
        )
        self.assertEqual(measurement["metadata"]["unit"], "UCUM:cm")
        self.assertTrue(
            any(row["metadata"]["pointer"] == "/futureExtension/a~1b" for row in rows)
        )
        conflict = deepcopy(document)
        conflict["measurements"][0]["complexValue"] = {}
        with self.assertRaisesRegex(ValueError, "oneof"):
            list(iter_document_cases(conflict))

    def test_subclass_merges_repeated_ancestor_observations(self):
        packet = json.loads(FIXTURE.read_text())
        child = packet["findings"][0]["term_id"]
        parent = sorted(direct_phenotype_parents()[child])[0]
        independent = {
            "id": "parent-independent",
            "term_id": parent,
            "status": "excluded",
            "evidence_ids": ["independent"],
        }
        packet["findings"].append(
            packet["findings"][0] | {"id": "parent", "term_id": parent}
        )
        packet["findings"].append(independent)
        joint = subclass_case(packet, child, parent)
        self.assertEqual(len(joint["observations"]), 2)
        self.assertEqual(set(joint["observations"]), {0, 3})
        self.assertEqual(len(joint["prior"]), 3)
        self.assertEqual(
            sorted(
                {
                    x
                    for report in joint["metadata"]["selected"]
                    for x in report["evidence_ids"]
                }
            ),
            [*packet["findings"][0]["evidence_ids"], "independent"],
        )
        with self.assertRaisesRegex(ValueError, "directly asserted"):
            subclass_case(packet, parent, child)

    def test_cli_descriptor_witness_has_every_field(self):
        command = [
            sys.executable,
            "-B",
            "-m",
            "phenotype",
            "probability-inventory",
            "--source",
            "phenopacket",
        ]
        rows = [
            json.loads(line)
            for line in subprocess.check_output(command, text=True).splitlines()
        ]
        fields = [
            row
            for row in rows
            if row["id"].startswith("phenotype:descriptor:")
            and row["id"].count(":") == 2
        ]
        self.assertEqual(len(fields), 302)
