"""Phenopacket report channels conditional on a selected positive finding."""

from collections import defaultdict
from datetime import datetime
from hashlib import sha256
import json
import re

from ..exchange import import_phenopacket
from ..probability import SEVERITY, iter_document_cases
from . import node, packet_graph, validate


def exact_months(event):
    if not event:
        return None
    value = event.get("age", {}).get("iso8601duration", "")
    match = re.fullmatch(r"P(?:(\d+)Y)?(?:(\d+)M)?", value)
    if match and any(match.groups()):
        return 12 * int(match[1] or 0) + int(match[2] or 0)
    return None


def ordinal_channel(nodes, anchor, name, labels, grade):
    """Factor one ordered report channel across cumulative grade thresholds.

    For grade j, only thresholds 1..j are true. The product of successive
    likelihood ratios telescopes to P(report | grade=j). A false-positive
    trait report has a uniform grade distribution. The synthetic grade prior
    is uniform conditional on activation, encoded by successive survival odds.
    """
    k = len(labels)
    weight = [
        0.13 ** abs(grade - j) / sum(0.13 ** abs(i - j) for i in range(k))
        for j in range(k)
    ]
    root = nodes[anchor]
    old = root["likelihood"]
    root["likelihood"] = [old[0] / k, old[1] * weight[0]]
    if any(a > 0 and b == 0 for a, b in zip(old, root["likelihood"], strict=True)):
        raise ValueError("Report likelihood underflow")
    positions = []
    parent = anchor
    for j in range(1, k):
        nodes.append(
            node(
                f"{root['id']}/{name}/{labels[j]}",
                [parent],
                (k - j) / (k - j + 1),
                [1.0, weight[j] / weight[j - 1]],
            )
        )
        parent = len(nodes) - 1
        positions.append(parent)
    return positions


def document_graph(document, queries=(), mode="joint"):
    """Joint v2 phenotype projection. Preserve unsupported time representations.

    Each accepted event supplies at most one joint status/annotation channel.
    Descriptors from a shared source must agree exactly. No resolutions are
    inferred for cases without a recorded resolution.
    """
    issues = []
    for row in iter_document_cases(document):
        if (
            row["family"] == "unsupported"
            or row["metadata"].get("role") == "structurally_preserved"
        ):
            issues.append(
                {
                    "pointer": row["metadata"]["pointer"],
                    "reason": row["metadata"].get("reason", "structural"),
                }
            )
    packet = import_phenopacket(document)["packet"]
    spec, audit = packet_graph(packet, queries, mode)
    positions = {v["id"]: i for i, v in enumerate(spec["nodes"])}
    nodes = spec["nodes"]
    contexts = defaultdict(list)
    for f in packet["findings"]:
        raw = f["phenotypic_feature"]
        if f["status"] == "excluded" and any(
            raw.get(k) for k in ("onset", "resolution", "severity")
        ):
            issues.append(
                {"id": f["id"], "reason": "descriptors on an excluded finding"}
            )
        contexts[f["term_id"]].append(f)
    channels = []
    for idx, report in enumerate(audit["selected"]):
        if report["status"] != "present":
            continue
        term = report["term"]
        attrs = {}
        for f in contexts[term]:
            if set(f["evidence_ids"]).isdisjoint(report["events"]):
                continue
            raw = f["phenotypic_feature"]
            item = {
                k: raw[k] for k in ("severity", "onset", "resolution") if raw.get(k)
            }
            if item:
                attrs[json.dumps(item, sort_keys=True)] = item
        if not attrs:
            continue
        if len(attrs) > 1:
            issues.append(
                {"term": term, "reason": "conflicting descriptors on a shared event"}
            )
            continue
        record = next(iter(attrs.values()))
        anchor = positions[term]

        def append(role, labels, grade):
            gates = ordinal_channel(
                nodes, anchor, f"report_{idx}/{role}", labels, grade
            )
            channels.append(
                {
                    "term": term,
                    "source_group": idx,
                    "role": role,
                    "levels": labels,
                    "observed_level": grade,
                    "thresholds": gates,
                }
            )

        if (severity := record.get("severity", {}).get("id")) in SEVERITY:
            append("severity_at_least", SEVERITY, SEVERITY.index(severity))
        start, end = record.get("onset"), record.get("resolution")
        first, last = exact_months(start), exact_months(end)
        if first is not None:
            append(
                "onset_age_months_ge",
                ["0", "12", "216", "780"],
                sum(first >= x for x in [12, 216, 780]),
            )
        if first is not None and last is not None:
            if last < first:
                raise ValueError("Resolution cannot precede onset")
            append(
                "duration_months_ge",
                ["0", "12", "60"],
                sum(last - first >= x for x in [12, 60]),
            )
        elif start and end and "timestamp" in start and "timestamp" in end:
            duration = datetime.fromisoformat(
                end["timestamp"]
            ) - datetime.fromisoformat(start["timestamp"])
            if duration.days < 0:
                raise ValueError("Resolution cannot precede onset")
            append(
                "duration_days_ge",
                ["0", "30", "365"],
                sum(duration.days >= x for x in [30, 365]),
            )
        elif end or (start and first is None):
            issues.append(
                {"term": term, "reason": "unmatched time axes retained structurally"}
            )
    digest = sha256(
        json.dumps(document, sort_keys=True, allow_nan=False).encode()
    ).hexdigest()
    spec["provenance"] += (
        f", ordered synthetic severity and course channels, document sha256={digest}"
    )
    return validate(spec), audit | {"channels": channels, "issues": issues}
