"""Compile synthetic likelihood cases for phenotype and GA4GH field inventories."""

from collections import Counter
from datetime import datetime, timezone
from functools import lru_cache
import gzip
from hashlib import sha256
import json
from math import isfinite
from pathlib import Path
import re

from .fields import bindings, encode
from .model import checked_packet, reconcile
from .spec import CATALOG

DATA = Path(__file__).with_name("data")
TAXA = {
    "hp": ["NCBITaxon:9606"],
    "dpo": ["NCBITaxon:7227"],
    "hao": ["NCBITaxon:7399"],
    "pato": [],
}
PHENOTYPE_PROFILES = {
    "trait_presence": (
        [0.30, 0.70],
        [[0.81, 0.09], [0.09, 0.81], [0.05, 0.05], [0.05, 0.05]],
    ),
    "annotation_selected": (
        [0.20, 0.80],
        [[0.72, 0.18], [0.18, 0.72], [0.05, 0.05], [0.05, 0.05]],
    ),
    "comparison_annotation": (
        [0.35, 0.65],
        [[0.702, 0.198], [0.198, 0.702], [0.05, 0.05], [0.05, 0.05]],
    ),
    "anatomy_assigned": (
        [0.45, 0.55],
        [[0.765, 0.135], [0.135, 0.765], [0.05, 0.05], [0.05, 0.05]],
    ),
    "quality_assigned": (
        [0.25, 0.75],
        [[0.675, 0.225], [0.225, 0.675], [0.05, 0.05], [0.05, 0.05]],
    ),
}
# All profiles use the same reporting states; uncertainty and missingness are
# uninformative under the explicitly declared synthetic ascertainment model.
OUTCOMES = ["present", "excluded", "uncertain", "unobserved"]
WHOLE = {
    "int32",
    "int64",
    "uint32",
    "uint64",
    "sint32",
    "sint64",
    "fixed32",
    "fixed64",
    "sfixed32",
    "sfixed64",
}
COUNTS = {
    ("RadiationTherapy", "fractions"),
    ("VitalStatus", "survival_time_in_days"),
}
STRUCTURAL_PROJECTIONS = (".org.ga4gh.", ".google.protobuf.")
TIME_DAYS = {
    ("Age", "iso8601duration"),
    ("VitalStatus", "survival_time_in_days"),
    ("GestationalAge", "days"),
    ("GestationalAge", "weeks"),
}
SEVERITY = ["HP:0012827", "HP:0012825", "HP:0012826", "HP:0012828", "HP:0012829"]
DURATION = re.compile(
    r"P(?=\d|T\d)(?:(\d+)Y)?(?:(\d+)M)?(?:(\d+)W)?(?:(\d+)D)?(?:T(?=\d)(?:(\d+)H)?(?:(\d+)M)?(?:(\d+(?:\.\d+)?)S)?)?"
)
STAMP = ".google.protobuf.Timestamp"


@lru_cache
def load_inventory():
    with gzip.open(DATA / "probability-inventory.json.gz", "rt") as stream:
        inventory = json.load(stream)
    if inventory["format"] != 1:
        raise ValueError("Unsupported phenotype inventory format")
    return inventory


def deterministic(identifier, metadata, value, *, kind="equal", expected=None):
    constraint = {"kind": kind, "actual": value}
    if kind in {"equal", "member"}:
        constraint["expected"] = (
            value if kind == "equal" and expected is None else expected
        )
    return {
        "id": identifier,
        "family": "deterministic",
        "metadata": metadata,
        "constraint": constraint,
    }


def categories(identifier, labels, observation, metadata, *, prior=None, accuracy=0.82):
    if len(labels) < 2 or len(set(labels)) != len(labels):
        raise ValueError("Need at least two distinct labels")
    size = len(labels)
    incorrect = (1 - accuracy) / (size - 1)
    return {
        "id": identifier,
        "family": "categorical",
        "prior": prior if prior is not None else [1 / size] * size,
        "likelihood": [
            [accuracy if row == col else incorrect for col in range(size)]
            for row in range(size)
        ],
        "observations": [labels.index(observation)],
        "metadata": metadata
        | {
            "states": labels,
            "outcomes": labels,
            "parameters": "synthetic uncalibrated profile v1",
        },
    }


def ordered_severity(identifier, value, metadata):
    """Nearest grades have higher synthetic confusion probability."""
    weights = [
        [0.13 ** abs(left - right) for right in range(len(SEVERITY))]
        for left in range(len(SEVERITY))
    ]
    column_sums = [sum(column) for column in zip(*weights, strict=True)]
    likelihood = [
        [weight / total for weight, total in zip(row, column_sums, strict=True)]
        for row in weights
    ]
    return {
        "id": identifier,
        "family": "categorical",
        "prior": [1 / len(SEVERITY)] * len(SEVERITY),
        "likelihood": likelihood,
        "observations": [SEVERITY.index(value)],
        "metadata": metadata
        | {
            "role": "ordinal_severity",
            "states": SEVERITY[:],
            "outcomes": SEVERITY[:],
            "parameters": "synthetic ordinal observation prior v1",
        },
    }


def duration_cases(identifier, value, metadata):
    """Model each declared duration component without calendar conversion."""
    if not isinstance(value, str) or not (parsed := DURATION.fullmatch(value)):
        raise ValueError("Unsupported ISO 8601 duration representation")
    for unit, text in zip(
        ("year", "month", "week", "day", "hour", "minute", "second"),
        parsed.groups(),
        strict=True,
    ):
        if text is None:
            continue
        amount = float(text)
        if amount == 0:
            yield deterministic(
                f"{identifier}:{unit}",
                metadata | {"unit": unit, "role": "exact_zero_duration_component"},
                amount,
            )
        elif isfinite(amount):
            yield {
                "id": f"{identifier}:{unit}",
                "family": "lognormal",
                "mean": 0.0,
                "variance": 1.0,
                "noise": 0.25,
                "observations": [amount],
                "metadata": metadata
                | {
                    "unit": unit,
                    "role": "positive_duration_component",
                    "parameters": "synthetic log-scale duration prior v1",
                },
            }
        else:
            raise ValueError("Non-finite duration component")


def term_case(source, term, role, identifier, metadata, *, reports=("present",)):
    prior, likelihood = PHENOTYPE_PROFILES[role]
    return {
        "id": identifier,
        "family": "categorical",
        "prior": list(prior),
        "likelihood": [list(row) for row in likelihood],
        "observations": [OUTCOMES.index(report) for report in reports],
        "metadata": metadata
        | {
            "term": term,
            "source": source,
            "role": role,
            "states": ["applies", "does_not_apply"],
            "outcomes": OUTCOMES[:],
            "parameters": "synthetic uncalibrated profile v1",
            "missingness": "uncertain and unobserved have equal likelihood across states",
        },
    }


def ontology_cases(ontology, data):
    observed_ids = sorted(item["id"] for item in data["terms"])
    for term in data["terms"]:
        term_id = term["id"]
        identifier = f"phenotype:ontology:{ontology}:{term_id}"
        metadata = {
            "source": ontology,
            "term": term_id,
            "ontology_parents": term["parents"],
            "taxon_scope": TAXA.get(ontology, []),
            "evidence_dependency": "one direct source group per likelihood",
        }
        if term["obsolete"]:
            role = "obsolete_term"
            yield deterministic(
                identifier,
                metadata | {"role": role},
                term_id,
                kind="member",
                expected=[term_id],
            )
            continue
        if ontology in {"hp", "dpo"}:
            role = (
                "trait_presence"
                if term["branch"] == "phenotype"
                else "annotation_selected"
            )
        else:
            role = {
                "hao": "anatomy_assigned",
                "pato": "quality_assigned",
                "upheno": "comparison_annotation",
            }[ontology]
        yield term_case(
            ontology,
            term_id,
            role,
            identifier,
            metadata
            | {
                "witness": "synthetic direct exam"
                if ontology in {"hp", "dpo"}
                else "synthetic annotation review"
            },
        )
    if len(observed_ids) != len(set(observed_ids)):
        raise ValueError(f"Duplicate ontology variable IDs in {ontology}")
    for left, predicate, right in data["comparison_links"]:
        identifier = f"phenotype:mapping:{left}:{predicate}:{right}"
        yield deterministic(
            identifier,
            {
                "role": "sourced_comparative_link",
                "source": ontology,
                "transfer_evidence": False,
            },
            [left, predicate, right],
            kind="array",
        )


def field_case(
    message, field, enums, identifier, metadata, *, value=None, witness=True
):
    name, field_type = field["name"], field["type"]
    short_name = message.rsplit(".", 1)[-1]
    key = (short_name, name)
    if message.startswith(STRUCTURAL_PROJECTIONS):
        # Imported coordinates and metadata have exact structural semantics.
        sample = (
            {}
            if field_type == "message"
            else ("synthetic" if field_type in {"string", "bytes"} else 0)
        )
        return deterministic(
            identifier,
            metadata | {"role": "imported_structure"},
            sample if witness else value,
        )
    if field_type == "message":
        return deterministic(
            identifier,
            metadata | {"role": "typed_structure"},
            {} if witness else value,
            kind="object",
        )
    if field_type == "enum":
        values = list(dict.fromkeys(item["symbol"] for item in enums[field["target"]]))
        if len(values) < 2:
            return deterministic(
                identifier,
                metadata | {"role": "fixed_enum"},
                values[0] if witness else value,
                kind="member",
                expected=values,
            )
        selected = values[-1] if witness else value
        if type(selected) is int:
            choices = [
                item["symbol"]
                for item in enums[field["target"]]
                if item["number"] == selected
            ]
            if not choices:
                raise ValueError(f"Unrecognized enum number for {identifier}")
            selected = choices[0]
        return categories(
            identifier, values, selected, metadata | {"role": "reported_enum"}
        )
    if field_type == "bool":
        if not witness and type(value) is not bool:
            raise ValueError(f"Expected boolean for {identifier}")
        return categories(
            identifier,
            ["false", "true"],
            "true" if witness or value else "false",
            metadata | {"role": "reported_indicator"},
        )
    if key in COUNTS:
        observation = 2 if witness else value
        if type(observation) is not int or observation < 0:
            raise ValueError(f"Expected nonnegative count for {identifier}")
        return {
            "id": identifier,
            "family": "gamma_poisson",
            "shape": 2.0,
            "rate": 1.0,
            "observations": [observation],
            "metadata": metadata
            | {
                "role": "count",
                "parameters": "synthetic count prior v1",
                "unit": "day" if key in TIME_DAYS else "count",
            },
        }
    if field_type in {"double", "float"}:
        observation = 1.5 if witness else value
        if type(observation) not in {int, float} or not isfinite(observation):
            raise ValueError(f"Expected finite measurement for {identifier}")
        return {
            "id": identifier,
            "family": "gaussian",
            "mean": 0.0,
            "variance": 4.0,
            "noise": 1.0,
            "observations": [observation],
            "metadata": metadata
            | {
                "role": "reported_measurement",
                "unit": metadata.get(
                    "unit", "synthetic unit" if witness else "unit absent"
                ),
                "parameters": "synthetic Gaussian measurement model v1",
            },
        }
    if field_type in WHOLE:
        observation = 2 if witness else value
        if type(observation) is not int or observation < 0:
            raise ValueError(f"Expected nonnegative value for {identifier}")
        if key == ("GestationalAge", "days") and not 0 <= observation <= 6:
            raise ValueError("Gestational age days need the range 0–6")
        if key == ("GestationalAge", "days"):
            labels = [str(day) for day in range(7)]
            return categories(
                identifier,
                labels,
                str(observation),
                metadata | {"role": "days_within_week", "unit": "day"},
            )
        return {
            "id": identifier,
            "family": "gamma_poisson",
            "shape": 2.0,
            "rate": 1.0,
            "observations": [observation],
            "metadata": metadata
            | {
                "role": "reported_nonnegative_integer",
                "unit": "week" if key in TIME_DAYS else "declared unit",
                "parameters": "synthetic count prior v1",
            },
        }
    if field_type in {"string", "bytes"}:
        return deterministic(
            identifier,
            metadata | {"role": "encoded_source_value"},
            "synthetic" if witness else value,
        )
    raise ValueError(f"Unsupported descriptor kind {field_type} for {identifier}")


def descriptor_metadata(message, field):
    return {
        "source": "phenopacket",
        "message": message,
        "field": field["name"],
        "wire_type": field.get("target", field["type"]),
        "json_name": field["json_name"],
        "field_number": field["number"],
        "repeated": field["repeated"],
        "oneof": field.get("oneof"),
    }


def schema_cases(schema):
    enums = schema["enums"]
    for message, specification in schema["messages"].items():
        by_choice = {}
        for field in specification["fields"]:
            identifier = f"phenotype:descriptor:{message}.{field['name']}"
            metadata = descriptor_metadata(message, field) | {
                "witness": "synthetic typed descriptor"
            }
            yield field_case(message, field, enums, identifier, metadata)
            if (message.rsplit(".", 1)[-1], field["name"]) == (
                "Age",
                "iso8601duration",
            ):
                yield from duration_cases(f"{identifier}:component", "P2D", metadata)
            if (message.rsplit(".", 1)[-1], field["name"]) == (
                "PhenotypicFeature",
                "severity",
            ):
                yield ordered_severity(f"{identifier}:ordinal", SEVERITY[2], metadata)
            if field["repeated"] and not specification["map_entry"]:
                yield {
                    "id": f"{identifier}:count",
                    "family": "gamma_poisson",
                    "shape": 2.0,
                    "rate": 1.0,
                    "observations": [1],
                    "metadata": metadata
                    | {
                        "role": "repeated_cardinality",
                        "parameters": "synthetic count prior v1",
                    },
                }
            if field.get("oneof"):
                by_choice.setdefault(field["oneof"], []).append(field["json_name"])
        for group, labels in sorted(by_choice.items()):
            identifier = f"phenotype:choice:{message}.{group}"
            for label in labels:
                # Test every named alternative with other alternatives in support.
                yield categories(
                    f"{identifier}:{label}",
                    ["unset", *labels],
                    label,
                    {
                        "source": "phenopacket",
                        "message": message,
                        "field": group,
                        "role": "mutually_exclusive_wire_alternative",
                        "witness": "synthetic active branch",
                    },
                )


def iter_cases(sources=None):
    """Yield distinct runnable or deterministic qualification cases for the inventory."""
    data = load_inventory()
    selected = (
        set(sources)
        if sources is not None
        else set(data["ontologies"]) | {"phenopacket"}
    )
    invalid = selected - (data["ontologies"].keys() | {"phenopacket"})
    if invalid:
        raise ValueError(f"Unknown phenotype inventories {sorted(invalid)}")
    for source, ontology in data["ontologies"].items():
        if source in selected:
            yield from ontology_cases(source, ontology)
    if "phenopacket" in selected:
        yield from schema_cases(data["schema"])


@lru_cache
def modeled_terms():
    return {
        term["id"]: source
        for source in ("hp", "dpo")
        for term in load_inventory()["ontologies"][source]["terms"]
        if not term["obsolete"] and term["branch"] == "phenotype"
    }


@lru_cache
def direct_phenotype_parents():
    return {
        term["id"]: frozenset(term["parents"])
        for source in ("hp", "dpo")
        for term in load_inventory()["ontologies"][source]["terms"]
        if term["id"] in modeled_terms()
    }


def subclass_case(packet, child, parent):
    """Compile an asserted parent-child pair with shared-source evidence reconciliation."""
    checked_packet(packet)
    if (
        parent not in direct_phenotype_parents().get(child, ())
        or parent not in modeled_terms()
    ):
        raise ValueError(
            "Expected an active, directly asserted phenotype subclass edge"
        )
    taxon = packet["taxon_id"]
    if taxon not in TAXA[modeled_terms()[child]]:
        raise ValueError("Phenotype subclass inference requires the source taxon")
    digest = sha256(encode(packet)).hexdigest()[:32]
    identifier = f"phenotype:subclass:{digest}:{child}:{parent}"
    labels = {
        (child, "present"): 0,
        (child, "excluded"): 1,
        (parent, "present"): 2,
        (parent, "excluded"): 3,
    }
    # Equal report-channel probability makes the latent evidence update depend
    # only on the reported child or parent status. The logical state
    # "child present, parent excluded" is absent from the state space.
    likelihood = [
        [0.45, 0.05, 0.05],
        [0.05, 0.45, 0.45],
        [0.45, 0.45, 0.05],
        [0.05, 0.05, 0.45],
    ]
    findings = [
        item
        for item in packet["findings"]
        if item["term_id"] in {child, parent}
        and item["status"] != "uncertain"
        and item.get("derived") is not True
    ]
    groups = []
    for finding in findings:
        ids = set(finding["evidence_ids"])
        matches = [group for group in groups if group[0] & ids]
        tags = {(finding["term_id"], finding["status"])}
        for group in matches:
            groups.remove(group)
            ids.update(group[0])
            tags.update(group[1])
        groups.append((ids, tags))
    selected = []
    unresolved = []
    for evidence, tags in sorted(groups, key=lambda group: sorted(group[0])):
        implication = {
            frozenset({(child, "present"), (parent, "present")}): (child, "present"),
            frozenset({(child, "excluded"), (parent, "excluded")}): (
                parent,
                "excluded",
            ),
        }.get(frozenset(tags))
        designation = next(iter(tags)) if len(tags) == 1 else implication
        if designation is None:
            unresolved.append(sorted(evidence))
        else:
            selected.append(
                {"observation": labels[designation], "evidence_ids": sorted(evidence)}
            )
    observations = [item["observation"] for item in selected]
    if not observations:
        likelihood = [[item * 0.9 for item in row] for row in likelihood] + [[0.1] * 3]
    return {
        "id": identifier,
        "family": "categorical",
        "prior": [0.2, 0.3, 0.5],
        "likelihood": likelihood,
        "observations": observations or [4],
        "metadata": {
            "source": modeled_terms()[child],
            "child": child,
            "parent": parent,
            "taxon": taxon,
            "role": "logical_subclass_pair",
            "selected": selected,
            "unresolved_source_groups": unresolved,
            "states": ["child_and_parent", "parent_only", "neither"],
            "outcomes": [
                "child_present",
                "child_excluded",
                "parent_present",
                "parent_excluded",
            ]
            + ([] if observations else ["unobserved"]),
            "parameters": "synthetic direct-subclass joint prior v1",
        },
    }


def iter_packet_cases(packet, registry=None):
    """Compile a sparse model and retain provenance for every supplied finding."""
    checked_packet(packet)
    scope = sha256(encode(packet)).hexdigest()[:32]
    configured = {
        (trait.taxon_id, trait.term_id): trait
        for trait in (CATALOG if registry is None else registry).values()
    }
    terms = sorted({item["term_id"] for item in packet["findings"]})
    for term in terms:
        taxon = packet["taxon_id"]
        identifier = f"phenotype:packet-trait:{scope}:{taxon}:{term}"
        chosen = configured.get((taxon, term))
        source = modeled_terms().get(term)
        accepted, evidence, repeated, conflicts, uncertain = reconcile(packet, term)
        reports = [finding["status"] for finding in accepted]
        meta = {
            "term": term,
            "taxon": taxon,
            "role": "trait_presence",
            "finding_ids": [finding["id"] for finding in accepted],
            "evidence_ids": sorted(evidence),
            "repeated_evidence_ids": sorted(repeated),
            "conflicting_evidence_ids": sorted(conflicts),
            "uncertain_evidence_ids": sorted(uncertain),
        }
        if chosen:
            likelihood = [[0.90 * item for item in row] for row in chosen.likelihood]
            likelihood += [[0.05, 0.05], [0.05, 0.05]]
            observations = [OUTCOMES.index(status) for status in reports]
            if not observations:
                observations = [2 if conflicts or uncertain else 3]
            yield {
                "id": identifier,
                "family": "categorical",
                "prior": list(chosen.prior),
                "likelihood": likelihood,
                "observations": observations,
                "metadata": meta
                | {
                    "source_sha256": chosen.sha256,
                    "states": OUTCOMES[:2],
                    "outcomes": OUTCOMES[:],
                },
            }
        elif source:
            yield term_case(
                source,
                term,
                "trait_presence",
                identifier,
                meta,
                reports=reports
                or (("uncertain",) if conflicts or uncertain else ("unobserved",)),
            )
        else:
            yield {
                "id": identifier,
                "family": "unsupported",
                "metadata": meta
                | {
                    "reason": "No declared phenotype model or term outside the active trait branches"
                },
            }
    for name, _, _, pointer, kind, payload in bindings(packet):
        value = (
            {} if kind == "object" else [] if kind == "array" else json.loads(payload)
        )
        yield deterministic(
            f"phenotype:packet-field:{scope}:{name}",
            {"pointer": pointer, "role": "exact_packet_field", "type": kind},
            value,
            kind=kind if kind in {"object", "array"} else "equal",
        )


def child_pointer(pointer, key):
    return pointer + "/" + str(key).replace("~", "~0").replace("/", "~1")


def exact_tree(namespace, pointer, value, *, message):
    """Ledger for unknown extensions and opaque imported JSON values."""
    for _, _, _, child, kind, payload in bindings(value):
        observed = (
            {} if kind == "object" else [] if kind == "array" else json.loads(payload)
        )
        yield deterministic(
            f"{namespace}{pointer}{child}",
            {
                "source": "phenopacket",
                "message": message,
                "pointer": pointer + child,
                "role": "structurally_preserved",
                "type": kind,
            },
            observed,
            kind=kind if kind in {"object", "array"} else "equal",
        )


def timestamp_case(identifier, value, meta):
    if not isinstance(value, str):
        raise ValueError("Expected a timestamp string")
    datetime_value = datetime.fromisoformat(value)
    if datetime_value.tzinfo is None:
        raise ValueError("Timestamp lacks an offset")
    origin = datetime(2000, 1, 1, tzinfo=timezone.utc)
    days = (datetime_value - origin).total_seconds() / 86_400
    return {
        "id": f"{identifier}:days",
        "family": "gaussian",
        "mean": 0.0,
        "variance": 1_000_000.0,
        "noise": 0.25,
        "observations": [days],
        "metadata": meta
        | {
            "role": "reported_event_timestamp",
            "unit": "days from 2000-01-01T00:00:00Z",
            "parameters": "synthetic event timestamp model v1",
        },
    }


def iter_document_cases(document, root="org.phenopackets.schema.v2.Phenopacket"):
    """Compile supplied Phenopackets protobuf-JSON field values against the descriptor."""
    schema = load_inventory()["schema"]
    messages = schema["messages"]
    digest = sha256(encode(document)).hexdigest()[:32]
    ns = f"phenotype:document:{digest}:"
    model_ns = f"phenotype:document-derived:{digest}:"

    def scalar_or_message(message, field, value, pointer, context):
        metadata = descriptor_metadata(message, field) | {"pointer": pointer}
        identifier = ns + pointer
        short_name = message.rsplit(".", 1)[-1]
        if value is None:
            yield deterministic(identifier, metadata | {"role": "explicit_null"}, None)
            return
        if field["type"] == "message":
            target = field["target"].removeprefix(".")
            if field["target"] == STAMP:
                yield deterministic(
                    identifier, metadata | {"role": "exact_timestamp"}, value
                )
                yield timestamp_case(model_ns + pointer, value, metadata)
            else:
                yield from visit(target, value, pointer)
            if (short_name, field["name"]) == ("PhenotypicFeature", "severity"):
                term_id = value.get("id")
                if term_id in SEVERITY:
                    yield ordered_severity(
                        model_ns + "ordinal:" + pointer, term_id, metadata
                    )
                else:
                    yield {
                        "id": model_ns + "ordinal:" + pointer,
                        "family": "unsupported",
                        "metadata": metadata
                        | {"reason": "Severity outside the declared five-state order"},
                    }
            return
        if field["type"] == "string" and not isinstance(value, str):
            raise ValueError(f"Expected a string for {pointer}")
        if (short_name, field["name"]) == ("Age", "iso8601duration"):
            yield from duration_cases(
                model_ns + "component:" + pointer, value, metadata
            )
        if field["type"] in {"float", "double"} and isinstance(
            context.get("unit"), dict
        ):
            unit = context["unit"].get("id")
            if isinstance(unit, str) and unit.strip():
                metadata["unit"] = unit
        yield field_case(
            message,
            field,
            schema["enums"],
            identifier,
            metadata,
            value=value,
            witness=False,
        )

    def visit(message, value, pointer):
        if not isinstance(value, dict):
            raise ValueError(f"Expected an object for {message} at {pointer}")
        if message.startswith("google.protobuf.Any"):
            yield from exact_tree(ns, pointer, value, message=message)
            return
        known = {field["json_name"]: field for field in messages[message]["fields"]}
        choice = {}
        populated = {}
        visited = set()
        for field in messages[message]["fields"]:
            known[field["name"]] = field
            if field.get("oneof"):
                choice.setdefault(field["oneof"], []).append(field["json_name"])
        yield deterministic(
            ns + pointer,
            {
                "source": "phenopacket",
                "message": message,
                "role": "typed_structure",
                "pointer": pointer,
            },
            {},
            kind="object",
        )
        for key, item in value.items():
            path = child_pointer(pointer, key)
            if key not in known:
                yield from exact_tree(ns, path, item, message=message)
                continue
            field = known[key]
            if field["number"] in visited:
                raise ValueError(f"Duplicate proto/JSON field alias at {path}")
            visited.add(field["number"])
            if field.get("oneof") and item is not None:
                group = field["oneof"]
                if group in populated:
                    raise ValueError(
                        f"Conflicting oneof entries in {message} at {path}"
                    )
                populated[group] = field["json_name"]
            if field["repeated"] and item is not None:
                target = field.get("target", "").removeprefix(".")
                if target and messages.get(target, {}).get("map_entry"):
                    if not isinstance(item, dict):
                        raise ValueError(f"Expected a map at {path}")
                    yield from exact_tree(ns, path, item, message=target)
                elif isinstance(item, list):
                    yield deterministic(
                        ns + path,
                        descriptor_metadata(message, field)
                        | {"pointer": path, "role": "repeated_container"},
                        [],
                        kind="array",
                    )
                    yield {
                        "id": model_ns + "count:" + path,
                        "family": "gamma_poisson",
                        "shape": 2.0,
                        "rate": 1.0,
                        "observations": [len(item)],
                        "metadata": descriptor_metadata(message, field)
                        | {
                            "pointer": path,
                            "role": "recorded_cardinality",
                            "parameters": "synthetic count prior v1",
                        },
                    }
                    for i, member in enumerate(item):
                        yield from scalar_or_message(
                            message, field, member, child_pointer(path, i), value
                        )
                else:
                    raise ValueError(f"Expected array at {path}")
            else:
                yield from scalar_or_message(message, field, item, path, value)
        for group, labels in choice.items():
            yield categories(
                model_ns + "choice:" + group + ":" + pointer,
                ["unset", *labels],
                populated.get(group, "unset"),
                {
                    "source": "phenopacket",
                    "message": message,
                    "pointer": pointer,
                    "role": "mutually_exclusive_wire_alternative",
                    "field": group,
                },
            )

    if root not in {
        "org.phenopackets.schema.v2.Phenopacket",
        "org.phenopackets.schema.v2.Cohort",
        "org.phenopackets.schema.v2.Family",
    }:
        raise ValueError("Expected Phenopacket, Family or Cohort")
    yield from visit(root, document, "")


def summary(sources=None):
    by_source = Counter()
    by_family = Counter()
    for case in iter_cases(sources):
        by_source[case["metadata"].get("source", "unspecified")] += 1
        by_family[case["family"]] += 1
    return {
        "sources": dict(sorted(by_source.items())),
        "families": dict(sorted(by_family.items())),
    }
