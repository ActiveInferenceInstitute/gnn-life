"""Conditional phenotype assignment graphs over the pinned ontology projections.

A node can activate only if all parents are active. Its independent innovation
probability p applies exactly once, regardless of the number of ancestry paths.
Likelihood arrays have axis [inactive, active]. All built-in parameters are
synthetic. No ancestry, trait measurement or patient evidence crosses taxa.
"""

from collections import Counter
from functools import lru_cache
from graphlib import TopologicalSorter
from hashlib import sha256
import json
from math import exp, isfinite, log

from ..model import checked_packet
from ..probability import (
    TAXA,
    direct_phenotype_parents,
    load_inventory,
    modeled_terms,
)

MODES = {"closures", "joint", "approximate"}
SYNTHETIC = "synthetic uncalibrated independent activation gates v1"


@lru_cache
def topology(source):
    if source not in ("hp", "dpo"):
        raise ValueError("Expected hp or dpo")
    registry = modeled_terms()
    return {
        term: sorted(
            p for p in direct_phenotype_parents()[term] if registry.get(p) == source
        )
        for term in sorted(registry)
        if registry[term] == source
    }


def closure(graph, terms):
    seen = set()
    todo = list(terms)
    while todo:
        term = todo.pop()
        if term not in graph:
            raise ValueError(f"Unknown or inactive source trait {term}")
        if term not in seen:
            seen.add(term)
            todo.extend(graph[term])
    return seen


def validate(spec):
    if spec["mode"] not in MODES or spec["source"] not in {
        "hp",
        "dpo",
        "entity_quality",
    }:
        raise ValueError("Unsupported graph source or mode")
    seen = set()
    if not spec["nodes"] or not spec["provenance"]:
        raise ValueError("Empty graph or parameter provenance")
    for i, node in enumerate(spec["nodes"]):
        name, parents = node["id"], node["parents"]
        p, likelihood = node["p"], node["likelihood"]
        if not isinstance(name, str) or not name or name in seen:
            raise ValueError("Invalid trait id")
        seen.add(name)
        if len(set(parents)) != len(parents) or any(
            type(k) is not int or not 0 <= k < i for k in parents
        ):
            raise ValueError("Parents must be unique earlier nodes")
        if type(p) not in (float, int) or not 0 <= p <= 1:
            raise ValueError("Invalid conditional probability")
        if (
            len(likelihood) != 2
            or any(
                type(v) not in (float, int) or not isfinite(v) or v < 0
                for v in likelihood
            )
            or max(likelihood) == 0
        ):
            raise ValueError("Invalid likelihood vector")
    return spec


def node(name, parents, p, likelihood=(1.0, 1.0)):
    return {
        "id": name,
        "parents": sorted(parents),
        "p": p,
        "likelihood": list(likelihood),
    }


def compile_graph(
    source,
    *,
    queries=None,
    evidence=None,
    mode="joint",
    parameters=None,
    provenance=SYNTHETIC,
):
    """Include the entire ancestral graph of every query and every observation."""
    graph = topology(source)
    evidence = evidence or {}
    parameters = parameters or {}
    if set(parameters) - graph.keys():
        raise ValueError("Unknown parameter id")
    if parameters and provenance == SYNTHETIC:
        raise ValueError("Supply explicit parameter provenance for overrides")
    chosen = set(graph) if queries is None else set(queries)
    chosen = closure(graph, chosen | set(evidence))
    ordered = TopologicalSorter({t: graph[t] for t in sorted(chosen)}).static_order()
    positions, nodes = {}, []
    for t in ordered:
        positions[t] = len(nodes)
        parents = [positions[u] for u in graph[t]]
        nodes.append(
            node(
                t,
                parents,
                parameters.get(t, 0.88 if parents else 0.6),
                evidence.get(t, (1.0, 1.0)),
            )
        )
    return validate(
        {"source": source, "mode": mode, "nodes": nodes, "provenance": provenance}
    )


def packet_graph(packet, queries=(), mode="joint"):
    """Quarantine conflicting or non-entailing claims from one source event.

    A shared positive descendant subsumes the ancestor. A shared negative
    ancestor subsumes the descendant. Incomparable same-event claims require
    a multivariate channel and cannot be counted independently.
    """
    checked_packet(packet)
    source = next((k for k in ("hp", "dpo") if packet["taxon_id"] in TAXA[k]), None)
    graph = topology(source)
    groups, ignored = [], {}
    for f in packet["findings"]:
        name = f["term_id"]
        if name not in graph or f.get("derived") or f["status"] == "uncertain":
            ignored[f["id"]] = (
                "unmodeled" if name not in graph else "neutral_or_derived"
            )
            continue
        keys, labels = set(f["evidence_ids"]), {(name, f["status"])}
        for peer in [g for g in groups if g[0] & keys]:
            groups.remove(peer)
            keys.update(peer[0])
            labels.update(peer[1])
        groups.append((keys, labels))
    votes, selected, withheld = Counter(), [], []
    for keys, labels in sorted(groups, key=lambda g: sorted(g[0])):

        def entails(claim):
            name, status = claim
            return all(
                status == other_status
                and (
                    other in closure(graph, [name])
                    if status == "present"
                    else name in closure(graph, [other])
                )
                for other, other_status in labels
            )

        candidates = [c for c in labels if entails(c)]
        if len(candidates) != 1:
            withheld.append(sorted(keys))
            continue
        name, status = candidates[0]
        votes[name] += 1 if status == "present" else -1
        selected.append({"term": name, "status": status, "events": sorted(keys)})
    # Normalize each likelihood by a state-independent factor.
    if any(abs(v) > 300 for v in votes.values()):
        raise ValueError("Report log odds exceed binary64 likelihood range")
    evidence = {
        name: [exp(-max(v, 0) * log(9)), exp(min(v, 0) * log(9))]
        for name, v in votes.items()
    }
    queries = set(queries) | {
        f["term_id"] for f in packet["findings"] if f["term_id"] in graph
    }
    digest = sha256(
        json.dumps(packet, sort_keys=True, allow_nan=False).encode()
    ).hexdigest()
    spec = compile_graph(
        source,
        queries=queries,
        evidence=evidence,
        mode=mode,
        provenance=f"{SYNTHETIC}, report accuracy 0.9, packet sha256={digest}",
    )
    return spec, {"selected": selected, "withheld": withheld, "ignored": ignored}


def append_course(spec, term):
    """Synthetic nested thresholds, timed onset, persistence and ascertainment."""
    spec = dict(spec, nodes=list(spec["nodes"]))
    nodes = spec["nodes"]
    pos = {n["id"]: i for i, n in enumerate(nodes)}
    if term not in pos:
        raise ValueError("Unknown course anchor")

    def add(label, parents, p, likelihood=(1.0, 1.0)):
        nodes.append(node(f"{term}/{label}", parents, p, likelihood))
        return len(nodes) - 1

    onset = add("onset_by_t0", [pos[term]], 0.55, (0.2, 0.8))
    persisted = add("persists_t0_t1", [onset], 0.7)
    moderate = add("at_least_moderate_t0", [onset], 0.4)
    severe = add("severe_t0", [moderate], 0.25)
    progressed = add("severe_persistent_t1", [persisted, severe], 0.5)
    exam = add("exam_t1", [], 0.8)
    add("detected_t1", [progressed, exam], 0.9, (0.1, 0.9))
    return validate(spec)


def entity_quality_graph(packets):
    """Separate taxon-scoped assignment events with no inferred equivalence."""
    ont = load_inventory()["ontologies"]
    terms = {
        src: {t["id"] for t in ont[src]["terms"] if not t["obsolete"]}
        for src in ("hao", "pato")
    }
    nodes = []
    for packet in packets:
        checked_packet(packet)
        taxon = packet["taxon_id"]
        if taxon not in {"NCBITaxon:258706", "NCBITaxon:7460"}:
            raise ValueError(
                "Only the two curated hymenopteran fixture taxa are supported"
            )
        if len(packet["findings"]) != 1:
            raise ValueError("One independent anatomical assessment per taxon")
        (finding,) = packet["findings"]
        eq = finding["entity_quality"]
        entity, quality = eq["entity_id"], eq["quality_id"]
        if (
            entity not in terms["hao"]
            or quality not in terms["pato"]
            or not eq["reference_group"]
        ):
            raise ValueError("Unknown entity, quality or reference group")
        if finding.get("derived"):
            raise ValueError("Derived report is not independent evidence")
        labels = {"present": (0.1, 0.9), "excluded": (0.9, 0.1), "uncertain": (1, 1)}
        idx = len(nodes)
        nodes.extend(
            [
                node(taxon + "/entity/" + entity, [], 0.95),
                node(taxon + "/quality/" + quality, [idx], 0.25),
                node(
                    taxon + "/assessment/" + finding["term_id"],
                    [idx + 1],
                    0.85,
                    labels[finding["status"]],
                ),
            ]
        )
    return validate(
        {
            "source": "entity_quality",
            "mode": "joint",
            "nodes": nodes,
            "provenance": SYNTHETIC + ", taxon-specific assignment",
        }
    )


def assignment_graph(sources, *, evidence=None, mode="closures"):
    """Entailed annotation activity on the active non-trait branches.

    An active node means the annotation or a more specific annotation applies
    in the shared context. Edges never cross namespaces. This is distinct from
    subject-level trait prevalence, morphology, and cross-taxon transfer.
    """
    ontology = load_inventory()["ontologies"]
    sources = set(sources)
    if not sources or sources - ontology.keys():
        raise ValueError("Specify known ontology assignment sources")
    assignments = {}
    for source in sorted(sources):
        terms = ontology[source]["terms"]
        ids = {
            t["id"]
            for t in terms
            if not t["obsolete"] and t["id"] not in modeled_terms()
        }
        for term in terms:
            if term["id"] in ids:
                assignments[term["id"]] = sorted(ids.intersection(term["parents"]))
    evidence = evidence or {}
    if set(evidence) - assignments.keys():
        raise ValueError("Unknown annotation or ineligible phenotype trait")
    ordered = TopologicalSorter(
        {t: assignments[t] for t in sorted(assignments)}
    ).static_order()
    index, nodes = {}, []
    for t in ordered:
        index[t] = len(nodes)
        parents = [index[k] for k in assignments[t]]
        nodes.append(
            node(t, parents, 0.97 if parents else 0.8, evidence.get(t, (1.0, 1.0)))
        )
    return validate(
        {
            "source": "entity_quality",
            "mode": mode,
            "nodes": nodes,
            "provenance": SYNTHETIC
            + ", within-namespace annotation closure only, no biological "
            "transfer, namespaces=" + ",".join(sorted(sources)),
        }
    )


def events_graph(packet, asof=None, queries=(), mode="joint"):
    """V2 report projection with a shared latent propensity and dated assessments.

    Record copies are owned by the record channel after joint reconciliation.
    Only eligible phenotype events enter this standalone trait projection.
    """
    from ..joint_factors.events import reconcile, timestamp

    reconciled = reconcile(packet, asof=asof)
    source = next((k for k in ("hp", "dpo") if packet["taxon_id"] in TAXA[k]), None)
    allowed = topology(source)
    times, outside = {}, {}
    for row in reconciled["accepted"]:
        if row["channel"] != "phenotype":
            outside[row["id"]] = "record_channel"
        elif row["term_id"] not in allowed:
            outside[row["id"]] = "unmodeled_trait"
        elif row["status"] not in {"present", "excluded"}:
            outside[row["id"]] = "no_binary_assessment"
        else:
            times.setdefault(timestamp(row["effective_at"]).isoformat(), []).append(row)
    if not times:
        raise ValueError("No eligible phenotype events at this as-of time")
    requested = set(queries)
    active = requested | {row["term_id"] for rows in times.values() for row in rows}
    graph = compile_graph(source, queries=active, mode=mode)
    nodes = graph["nodes"]
    propensity = {n["id"]: i for i, n in enumerate(nodes)}
    for n in nodes:
        n["id"] += "/subject_propensity"
    audit = {
        "asof": asof,
        "ignored": reconciled["ignored"],
        "outside": outside,
        "conflicts": reconciled["conflicts"],
        "windows": {},
    }
    for when, rows in sorted(times.items()):
        local, info = packet_graph(
            {
                "subject_id": packet["subject_id"],
                "taxon_id": packet["taxon_id"],
                "schema_version": 1,
                "findings": [
                    {k: r[k] for k in ("term_id", "id", "status", "evidence_ids")}
                    for r in rows
                ],
            },
            queries=active,
        )
        offset = len(nodes)
        for n in local["nodes"]:
            parents = [propensity[n["id"]]] + [offset + j for j in n["parents"]]
            nodes.append(node(n["id"] + "@" + when, parents, 0.9, n["likelihood"]))
        audit["windows"][when] = info | {"event_ids": [r["event_id"] for r in rows]}
    binding = sha256(
        json.dumps(times, sort_keys=True, allow_nan=False).encode()
    ).hexdigest()
    graph["provenance"] += (
        f", asof={asof}, phenotype windows sha256={binding}, "
        "shared propensity, window gate 0.9, report accuracy 0.9"
    )
    return validate(graph), audit
