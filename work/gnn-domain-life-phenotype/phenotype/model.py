"""Typed phenotype evidence and finite Bayesian updates."""

from collections import Counter
from collections.abc import Mapping
from copy import deepcopy
from math import exp, log
import re


from .spec import CATALOG

MODELS = {
    name: (model.taxon_id, model.term_id, model.prior[0])
    for name, model in CATALOG.items()
}
STATUSES = frozenset({"present", "excluded", "uncertain"})
ALLOWED_TAXON = re.compile(r"NCBITaxon:[1-9][0-9]*")
TERM = re.compile(r"[A-Za-z][A-Za-z0-9_.-]*:[A-Za-z0-9_.-]+")


def nonempty(value):
    return isinstance(value, str) and bool(value.strip())


def checked_packet(packet):
    if not isinstance(packet, Mapping):
        raise ValueError("expected an evidence packet object")
    if type(packet.get("schema_version")) is not int or packet["schema_version"] != 1:
        raise ValueError("expected evidence packet schema_version 1")
    taxon = packet.get("taxon_id")
    if not isinstance(taxon, str) or not ALLOWED_TAXON.fullmatch(taxon):
        raise ValueError("require an explicit NCBITaxon identifier")
    if not nonempty(packet.get("subject_id")) or not isinstance(
        packet.get("findings"), list
    ):
        raise ValueError("require a subject identifier and findings array")
    ids = set()
    for finding in packet["findings"]:
        if not isinstance(finding, Mapping):
            raise ValueError("each finding must be an object")
        identifier = finding.get("id")
        if not nonempty(identifier) or identifier in ids:
            raise ValueError("require distinct and nonempty finding IDs")
        ids.add(identifier)
        term = finding.get("term_id")
        if not isinstance(term, str) or not TERM.fullmatch(term):
            raise ValueError("require a term identifier as a CURIE")
        prefixes = (("HP:", "NCBITaxon:9606"), ("FBcv:", "NCBITaxon:7227"))
        for prefix, expected_taxon in prefixes:
            if term.startswith(prefix) and taxon != expected_taxon:
                raise ValueError(f"{term} is outside the supported taxon {taxon}")
        for example_taxon, example_term, _ in MODELS.values():
            if term == example_term and taxon != example_taxon:
                raise ValueError(f"{term} is outside the supported taxon {taxon}")
        if (
            not isinstance(finding.get("status"), str)
            or finding["status"] not in STATUSES
        ):
            raise ValueError("expected present, excluded or uncertain finding status")
        evidence = finding.get("evidence_ids")
        if (
            not isinstance(evidence, list)
            or not evidence
            or not all(map(nonempty, evidence))
        ):
            raise ValueError("require evidence IDs for each finding")
        if len(evidence) != len(set(evidence)):
            raise ValueError("duplicate evidence within one finding")
    return packet


def reconcile(packet, term):
    findings = [f for f in packet["findings"] if f["term_id"] == term]
    observations = {}
    uncertain = set()
    direct = {}
    for finding in findings:
        if finding.get("derived") is True:
            continue
        ids = set(finding["evidence_ids"])
        if finding["status"] == "uncertain":
            uncertain.update(ids)
            continue
        direct[finding["id"]] = finding
        for evidence_id in ids:
            observations.setdefault(evidence_id, set()).add(finding["id"])

    # A connected group of assertions with common evidence contributes at most
    # one observation, even when the same source appears through a derived chain.
    repeated = {key for key, group in observations.items() if len(group) > 1}
    conflicts = set()
    visited = set()
    accepted = []
    contributing_evidence = set()
    for root in sorted(direct):
        if root in visited:
            continue
        group = [root]
        evidence = set()
        statuses = set()
        visited.add(root)
        for identifier in group:
            finding = direct[identifier]
            statuses.add(finding["status"])
            for evidence_id in set(finding["evidence_ids"]) - evidence:
                evidence.add(evidence_id)
                neighbors = observations[evidence_id] - visited
                visited.update(neighbors)
                group.extend(sorted(neighbors))
        if len(statuses) > 1:
            conflicts.update(evidence)
            continue
        contributing_evidence.update(evidence)
        accepted.append(direct[root])
    return accepted, contributing_evidence, repeated, conflicts, uncertain


def summarize(packet, model):
    term, prior = model.term_id, model.prior[0]
    accepted, contributing_evidence, repeated, conflicts, uncertain = reconcile(
        packet, term
    )
    # A is indexed by observation row and hidden-state column.
    counts = Counter(f["status"] for f in accepted)
    log_odds = log(prior) - log(model.prior[1])
    for status, (p_if_present, p_if_excluded) in zip(
        ("present", "excluded"), model.likelihood, strict=True
    ):
        log_odds += counts[status] * (log(p_if_present) - log(p_if_excluded))
    posterior = (
        1 / (1 + exp(-log_odds))
        if log_odds >= 0
        else exp(log_odds) / (1 + exp(log_odds))
    )
    return {
        "gnn_sha256": model.sha256,
        "term_id": term,
        "prior_present": prior,
        "posterior_present": posterior if accepted else prior,
        "observation_state": "observed"
        if accepted
        else "uncertain"
        if conflicts or uncertain
        else "unobserved",
        "finding_ids": [finding["id"] for finding in accepted],
        "evidence_ids": sorted(contributing_evidence),
        "repeated_evidence_ids": sorted(repeated),
        "conflicting_evidence_ids": sorted(conflicts),
    }


def apply(packet, catalog=None):
    checked_packet(packet)
    if catalog is None:
        catalog = CATALOG
    applicable = {
        name: model
        for name, model in catalog.items()
        if packet["taxon_id"] == model.taxon_id
    }
    terms = {model.term_id for model in applicable.values()}
    if len(terms) != len(applicable):
        raise ValueError("Duplicate model for one taxon and trait")
    result = deepcopy(packet)
    result["unmodeled_term_ids"] = sorted(
        {item["term_id"] for item in packet["findings"]} - terms
    )
    result["phenotype_inference"] = {
        name: summarize(packet, model) for name, model in applicable.items()
    }
    return result
