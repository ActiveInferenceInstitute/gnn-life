"""Build the versioned, compact probability inventory from pinned source inputs."""

import argparse
from collections import Counter, defaultdict
import gzip
from hashlib import file_digest
import json
from pathlib import Path

DATA = Path(__file__).with_name("data")


def verify(path, expected):
    with path.open("rb") as stream:
        found = file_digest(stream, "sha256").hexdigest()
    if found != expected:
        raise ValueError(f"SHA-256 mismatch for {path.name}")
    return path


def read_pins():
    return json.loads((DATA / "source-pins.json").read_text())


def terms(path):
    """Stream term stanzas and project only identity, lineage and mappings."""
    row = None
    with path.open(encoding="utf-8") as stream:
        for line in stream:
            if line.startswith("["):
                if row and "id" in row:
                    yield row
                row = {"parents": [], "links": []} if line.strip() == "[Term]" else None
            elif row is not None:
                key, _, value = line.strip().partition(": ")
                if key in {"id", "is_obsolete", "namespace"}:
                    row[key] = value.split()[0]
                elif key == "is_a":
                    row["parents"].append(value.split()[0])
                elif key == "property_value" and value.startswith(
                    "vocab:crossSpeciesExactMatch "
                ):
                    predicate, target, *_ = value.split()
                    row["links"].append((predicate, target))
    if row and "id" in row:
        yield row


def project_terms(path, namespace):
    own = {}
    source_counts = Counter()
    mappings = set()
    eligible = {"HP", "FBcv", "UPHENO"}
    for term in terms(path):
        identifier = term["id"]
        prefix = identifier.partition(":")[0]
        source_counts[prefix] += 1
        if prefix == namespace:
            if identifier in own:
                raise ValueError(f"Duplicate term {identifier}")
            own[identifier] = {
                "id": identifier,
                "parents": sorted(set(term["parents"])),
                "obsolete": term.get("is_obsolete") == "true",
            }
        if (
            namespace == "UPHENO"
            and prefix in eligible
            and term.get("is_obsolete") != "true"
        ):
            for predicate, target in term["links"]:
                if (
                    target.partition(":")[0] in eligible
                    and target.partition(":")[0] != prefix
                ):
                    mappings.add((identifier, predicate, target))
            for target in term["parents"]:
                if target.startswith("UPHENO:") and prefix in {"FBcv", "HP"}:
                    mappings.add((identifier, "is_a", target))

    # The HPO abnormality branch and the DPO phenotype branch denote traits.
    # Other branches describe selectable annotation modifiers.
    if namespace in {"HP", "FBcv"}:
        root = "HP:0000118" if namespace == "HP" else "FBcv:0000347"
        children = defaultdict(list)
        for term in own.values():
            for parent in term["parents"]:
                children[parent].append(term["id"])
        queue = [root]
        reachable = {root}
        for parent in queue:
            for child in children[parent]:
                if child not in reachable:
                    reachable.add(child)
                    queue.append(child)
        for identifier, term in own.items():
            term["branch"] = "phenotype" if identifier in reachable else "annotation"
    return {
        "terms": sorted(own.values(), key=lambda item: item["id"]),
        "source_namespace_counts": dict(sorted(source_counts.items())),
        "comparison_links": sorted(mappings),
    }


def describe_fields(path):
    from google.protobuf import descriptor_pb2

    definition = descriptor_pb2.FileDescriptorSet.FromString(path.read_bytes())
    enums = {}
    messages = {}

    def enum_key(parent, enum):
        enums[f".{parent}.{enum.name}"] = [
            {"symbol": value.name, "number": value.number} for value in enum.value
        ]

    def message(parent, descriptor):
        name = f"{parent}.{descriptor.name}"
        oneofs = [one.name for one in descriptor.oneof_decl]
        fields = []
        for field in descriptor.field:
            info = {
                "name": field.name,
                "json_name": field.json_name,
                "number": field.number,
                "type": descriptor_pb2.FieldDescriptorProto.Type.Name(field.type)[
                    5:
                ].lower(),
                "repeated": field.label
                == descriptor_pb2.FieldDescriptorProto.LABEL_REPEATED,
            }
            if field.type_name:
                info["target"] = field.type_name
            if field.HasField("oneof_index"):
                info["oneof"] = oneofs[field.oneof_index]
            fields.append(info)
        messages[name] = {"fields": fields, "map_entry": descriptor.options.map_entry}
        for item in descriptor.nested_type:
            message(name, item)
        for item in descriptor.enum_type:
            enum_key(name, item)

    for file in definition.file:
        for item in file.message_type:
            message(file.package, item)
        for item in file.enum_type:
            enum_key(file.package, item)
    if (
        not {
            "org.phenopackets.schema.v2.Phenopacket",
            "org.phenopackets.schema.v2.Family",
            "org.phenopackets.schema.v2.Cohort",
        }
        <= messages.keys()
    ):
        raise ValueError("Incomplete GA4GH Phenopackets v2 descriptor")
    return {"messages": messages, "enums": enums}


def generate(source_dir, destination):
    sources = read_pins()
    for artifact in sources.values():
        verify(source_dir / artifact["artifact"], artifact["sha256"])
    indexes = {
        name: project_terms(source_dir / pin["artifact"], pin["namespace"])
        for name, pin in sources.items()
        if "namespace" in pin
    }
    descriptor = verify(
        source_dir / "packet.desc", sources["phenopacket"]["descriptor_sha256"]
    )
    payload = {
        "format": 1,
        "sources": sources,
        "ontologies": indexes,
        "schema": describe_fields(descriptor),
    }
    destination.write_bytes(
        gzip.compress(
            json.dumps(
                payload, ensure_ascii=True, sort_keys=True, separators=(",", ":")
            ).encode(),
            compresslevel=9,
            mtime=0,
        )
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source_dir", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    generate(args.source_dir, args.destination)
