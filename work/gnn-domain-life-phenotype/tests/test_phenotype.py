import base64
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import unittest

from phenotype.exchange import export_phenopacket, import_phenopacket
from phenotype.model import MODELS, apply
from phenotype.ontology import index


class DomainTests(unittest.TestCase):
    def test_standalone_models(self):
        for name, (taxon, term, prior) in MODELS.items():
            with self.subTest(name=name):
                run = subprocess.run([sys.executable, "-m", "phenotype", "infer", name],
                                     check=True, capture_output=True, text=True)
                result = json.loads(run.stdout)
                self.assertEqual(result["term_id"], term)
                self.assertGreater(result["posterior_present"], prior)
                model = Path("studies", name + ".gnn.md").read_text()
                self.assertIn(f"D={{{prior},{1 - prior:.2f}}}", model)
                self.assertIn(taxon, model)

    def test_missing_excluded_uncertain_and_conflicting(self):
        packet = {"schema_version": 1, "subject_id": "test", "taxon_id": "NCBITaxon:9606", "findings": []}
        def posterior():
            return apply(packet)["phenotype_inference"]["human"]

        self.assertEqual(posterior()["observation_state"], "unobserved")
        finding = {"id": "source", "term_id": "HP:0001363", "status": "uncertain", "evidence_ids": ["one"]}
        packet["findings"].append(finding)
        self.assertEqual(posterior()["observation_state"], "uncertain")
        self.assertEqual(posterior()["posterior_present"], 0.2)
        finding["status"] = "excluded"
        observed = posterior()["posterior_present"]
        self.assertLess(observed, 0.2)
        packet["findings"].extend([
            dict(finding, id="second", evidence_ids=["one", "two"]),
            dict(finding, id="third", evidence_ids=["two"]),
        ])
        self.assertAlmostEqual(posterior()["posterior_present"], observed)
        self.assertEqual(posterior()["evidence_ids"], ["one", "two"])
        packet["findings"][-1]["status"] = "present"
        self.assertEqual(posterior()["conflicting_evidence_ids"], ["one", "two"])
        self.assertEqual(posterior()["posterior_present"], 0.2)
        finding["term_id"] = "FBcv:0000416"
        with self.assertRaisesRegex(ValueError, "outside"):
            posterior()

    def test_phenopacket_round_trip(self):
        source = json.loads(Path("fixtures/phenopacket.json").read_text())
        source["phenotypicFeatures"][0]["severity"] = {"id": "HP:0012828", "label": "Severe"}
        view = import_phenopacket(source)
        self.assertEqual(view["packet"]["findings"][0]["status"], "excluded")
        bridged = apply(view["packet"])
        self.assertEqual(bridged["findings"], view["packet"]["findings"])
        self.assertEqual(export_phenopacket(view), source)
        view["packet"]["findings"][0]["status"] = "present"
        with self.assertRaisesRegex(ValueError, "edited"):
            export_phenopacket(view)

    def test_ontology_formats(self):
        for suffix, format_ in {"obo": "obo", "json": "obographs", "owl": "owl-rdfxml"}.items():
            with self.subTest(format_=format_):
                source = Path("fixtures", "synthetic." + suffix).read_bytes()
                result = index(source, format_, version="1", license_id="CC0-1.0", source_url="urn:example")
                self.assertEqual(len(result["terms"]), 2)
                self.assertEqual(result["relations"][0]["object"], "EXAMPLE:0001")
                self.assertEqual(result["ontology"]["sha256"], hashlib.sha256(source).hexdigest())
                self.assertEqual(base64.b64decode(result["source_base64"]), source)

    def test_xml_doctype_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "DTDs"):
            index(b'<!DOCTYPE test> <test/>', "owl-rdfxml", version="1", license_id="CC0-1.0", source_url="urn:example")
