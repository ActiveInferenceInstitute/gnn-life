import json
from pathlib import Path
import unittest

from phenotype.comparison import compare


ROOT = Path(__file__).resolve().parents[1]


def read(path):
    return json.loads((ROOT / path).read_text())


class ComparisonTests(unittest.TestCase):
    def test_sides_keep_their_own_lineage(self):
        ant = read("phenotype/fixtures/ant.json")
        bee = read("phenotype/fixtures/bee.json")
        mapping = read("fixtures/shared-quality.json")
        result = compare(ant, bee, mapping)
        self.assertEqual(result["left"]["inference"]["evidence_ids"], ["ant-source-1"])
        self.assertEqual(result["right"]["inference"]["evidence_ids"], ["bee-source-1"])
        with self.assertRaisesRegex(ValueError, "Mapping taxon differs"):
            compare(bee, ant, mapping)
        mapping["quality_id"] = "PATO:0000001"
        with self.assertRaisesRegex(ValueError, "incompatible entity"):
            compare(ant, bee, mapping)
