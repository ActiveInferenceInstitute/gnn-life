"""Machine-readable disposition of every pinned phenotype dependency."""

from collections import Counter

from ..probability import load_inventory, modeled_terms
from . import topology


def dependency_rows():
    data = load_inventory()
    registry = modeled_terms()
    for source, ontology in data["ontologies"].items():
        graph = topology(source) if source in ("hp", "dpo") else {}
        annotations = {
            t["id"]
            for t in ontology["terms"]
            if not t["obsolete"] and t["id"] not in registry
        }
        for item in ontology["terms"]:
            term = item["id"]
            role = (
                "obsolete_registry"
                if item["obsolete"]
                else "joint_activation"
                if term in registry
                else "taxon_scoped_assignment"
                if source in ("hao", "pato")
                else "annotation_choice"
            )
            yield {
                "id": f"phenotype:ontology:{source}:{term}",
                "source": source,
                "kind": "ontology_variable",
                "role": role,
                "term": term,
                "parameters": "structural" if item["obsolete"] else "synthetic",
            }
            for parent in item["parents"]:
                yield {
                    "id": f"parent:{source}:{term}>{parent}",
                    "source": source,
                    "kind": "parent_relation",
                    "role": "hard_implication"
                    if parent in graph.get(term, ())
                    else "conditional_annotation_ancestry"
                    if term in annotations and parent in annotations
                    else "structural_relation",
                    "child": term,
                    "parent": parent,
                }
        for left, predicate, right in ontology["comparison_links"]:
            yield {
                "id": f"phenotype:mapping:{left}:{predicate}:{right}",
                "source": source,
                "kind": "cross_ontology_relation",
                "role": "structural_relation",
                "left": left,
                "right": right,
                "predicate": predicate,
                "transfer_evidence": False,
            }
    for message, desc in data["schema"]["messages"].items():
        parent = message.rsplit(".", 1)[-1]
        controls = {
            ("PhenotypicFeature", "type"): "taxon_constrained_trait",
            ("PhenotypicFeature", "excluded"): "report_status",
            ("PhenotypicFeature", "evidence"): "shared_event_identity",
            ("PhenotypicFeature", "severity"): "ordered_level_given_report",
            ("PhenotypicFeature", "onset"): "onset_age_given_report",
            ("PhenotypicFeature", "resolution"): "duration_given_onset_and_report",
            ("Individual", "taxonomy"): "taxon_scope",
            ("Individual", "id"): "subject_scope",
            ("Quantity", "value"): "numeric_with_unit",
            ("Quantity", "unit"): "measurement_unit",
        }
        for field in desc["fields"]:
            name = field["name"]
            yield {
                "id": f"phenotype:descriptor:{message}.{name}",
                "kind": "descriptor_field",
                "source": "phenopacket",
                "parent": message,
                "target": field.get("target", field["type"]),
                "oneof": field.get("oneof"),
                "repeated": field["repeated"],
                "role": controls.get((parent, name), "structural_or_local_field"),
            }


def summary():
    groups, roles, ids = Counter(), Counter(), set()
    for row in dependency_rows():
        if row["id"] in ids:
            raise ValueError("Repeated ledger identity " + row["id"])
        ids.add(row["id"])
        groups[row["kind"]] += 1
        roles[row["role"]] += 1
    return {"rows": len(ids), "groups": dict(groups), "roles": dict(roles)}
