"""Convert explicit Phenopackets v2 observations to the GNN evidence view."""

from copy import deepcopy
import hashlib
import json

from .model import checked_packet, nonempty


def _digest(value):
    data = json.dumps(
        value, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode()
    return hashlib.sha256(data).hexdigest()


def _term(ontology_class):
    if not isinstance(ontology_class, dict) or not nonempty(ontology_class.get("id")):
        raise ValueError("an ontology class requires an ID")
    return ontology_class["id"]


def _evidence_ids(subject, feature):
    """Index references by subject and stable source, independently of array position."""
    references = set()
    evidence = feature.get("evidence", [])
    if not isinstance(evidence, list):
        raise ValueError("Feature evidence must be an array")
    for entry in evidence:
        reference = entry.get("reference", {})
        if nonempty(reference.get("id")):
            references.add(("id", reference["id"].strip()))
        elif nonempty(reference.get("reference")):
            references.add(("uri", reference["reference"].strip()))
    if not references:
        # A feature without a traceable source cannot establish independence
        # from another unsourced assertion about the same trait.
        references.add(("unattributed", _term(feature["type"])))
    scope = [subject.get("id"), _term(subject.get("taxonomy"))]
    return sorted("phenopacket:" + _digest([scope, item]) for item in references)


def import_phenopacket(source):
    if not isinstance(source, dict):
        raise ValueError("expected a Phenopacket object")
    version = source.get("metaData", {}).get("phenopacketSchemaVersion")
    if not isinstance(version, str) or not (version == "2" or version.startswith("2.")):
        raise ValueError("expected Phenopackets major version 2")
    subject = source.get("subject", {})
    features = source.get("phenotypicFeatures", [])
    if not isinstance(features, list):
        raise ValueError("expected phenotypicFeatures array")
    findings = []
    for position, feature in enumerate(features):
        excluded = feature.get("excluded", False)
        if type(excluded) is not bool:
            raise ValueError("excluded must be a Boolean")
        feature_id = (
            f"phenopacket:{source.get('id', '')}:/phenotypicFeatures/{position}"
        )
        findings.append(
            {
                "id": feature_id,
                "term_id": _term(feature.get("type")),
                "status": "excluded" if excluded else "present",
                "evidence_ids": _evidence_ids(subject, feature),
                "phenotypic_feature": deepcopy(feature),
            }
        )
    packet = {
        "schema_version": 1,
        "subject_id": subject.get("id"),
        "taxon_id": _term(subject.get("taxonomy")),
        "findings": findings,
    }
    checked_packet(packet)
    return {
        "packet": packet,
        "source": deepcopy(source),
        "source_sha256": _digest(source),
    }


def export_phenopacket(imported):
    source = imported["source"]
    regenerated = import_phenopacket(source)
    if imported["source_sha256"] != regenerated["source_sha256"]:
        raise ValueError("source digest mismatch")
    if imported["packet"] != regenerated["packet"]:
        raise ValueError("the evidence view was edited and cannot be reconstructed")
    return source
