from copy import deepcopy
import io
import json
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
import unittest

from phenotype.exchange import import_phenopacket
from phenotype.fields import bindings, encode, write_gnn
from phenotype.model import apply
from phenotype.ontology import index
from phenotype.spec import CATALOG, load_model, STUDIES


def example():
    return json.loads(Path("fixtures/phenopacket.json").read_text())


class GNNTests(unittest.TestCase):
    def test_model_change_and_additional_trait(self):
        source = example()
        source["phenotypicFeatures"].append({"type": {"id": "HP:0001250"}})
        packet = import_phenopacket(source)["packet"]
        self.assertEqual(apply(packet)["unmodeled_term_ids"], ["HP:0001250"])
        with TemporaryDirectory() as folder:
            path = Path(folder) / "additional.gnn.md"
            text = (STUDIES / "human.gnn.md").read_text()
            text = text.replace("HP:0001363", "HP:0001250").replace(
                "D={0.2,0.80}", "D={0.4,0.6}"
            )
            text = text.replace("{{0.9,0.1},{0.1,0.9}}", "{{0.7,0.2},{0.3,0.8}}")
            path.write_text(text)
            trait = load_model(path)
            output = apply(packet, CATALOG | {"additional": trait})
            self.assertEqual(output["unmodeled_term_ids"], [])
            self.assertAlmostEqual(
                output["phenotype_inference"]["additional"]["posterior_present"], 0.7
            )
            self.assertAlmostEqual(
                output["phenotype_inference"]["human"]["posterior_present"], 1 / 37
            )
            self.assertEqual(
                output["phenotype_inference"]["additional"]["gnn_sha256"], trait.sha256
            )
            path.write_text(text.replace("{0.3,0.8}", "{0.4,0.8}"))
            with self.assertRaisesRegex(ValueError, "summing to one"):
                load_model(path)

    def test_duplicate_features_and_conflicts(self):
        for reference in ([], [{"reference": {"id": "EXAMPLE:Exam1"}}]):
            with self.subTest(reference=reference):
                source = example()
                features = source["phenotypicFeatures"]
                features[0].update(excluded=False, evidence=reference)
                features.append(deepcopy(features[0]))

                def result():
                    return apply(import_phenopacket(source)["packet"])[
                        "phenotype_inference"
                    ]["human"]

                self.assertAlmostEqual(result()["posterior_present"], 9 / 13)
                self.assertEqual(len(result()["repeated_evidence_ids"]), 1)
                features[1]["excluded"] = True
                self.assertAlmostEqual(result()["posterior_present"], 0.2)
                self.assertEqual(len(result()["conflicting_evidence_ids"]), 1)
                features[1].update(
                    excluded=False, evidence=[{"reference": {"id": "EXAMPLE:Exam2"}}]
                )
                self.assertAlmostEqual(result()["posterior_present"], 81 / 85)

    @unittest.skipUnless(
        shutil.which("julia"), "Julia is required for native binding replay"
    )
    def test_native_field_reconstruction(self):
        source = import_phenopacket(example())
        source["projection"] = index(
            Path("fixtures/synthetic.obo").read_bytes(),
            "obo",
            version="1",
            license_id="CC0-1.0",
            source_url="urn:example",
        )
        source["~special/"] = [{}, [], None, True, 1000, 2.25, "λ😅"]
        output = io.StringIO()
        write_gnn(source, output)
        rows = list(bindings(source))
        self.assertEqual(len(set(row[0] for row in rows)), len(rows))
        self.assertIn("/~0special~1/6", [row[3] for row in rows])
        for name, _, _, _, _, payload in rows:
            self.assertIn(f"{name}[{len(payload)},type=int]", output.getvalue())
        with TemporaryDirectory() as folder:
            path = Path(folder) / "binding.gnn.md"
            path.write_text(output.getvalue())
            command = ["julia", "--startup-file=no", "phenotype/reconstruct.jl", path]
            self.assertEqual(subprocess.check_output(command), encode(source))
            path.write_text(output.getvalue().replace("={123}", "={125}", 1))
            self.assertNotEqual(
                subprocess.run(command, capture_output=True).returncode, 0
            )
