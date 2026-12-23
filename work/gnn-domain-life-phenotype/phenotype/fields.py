"""Typed, executable GNN bindings for packet and ontology JSON trees."""

from hashlib import sha256
import json


def encode(value):
    return json.dumps(
        value, ensure_ascii=True, separators=(",", ":"), allow_nan=False
    ).encode()


def bindings(value, pointer="", parent="-", key=None):
    name = "v" + sha256(("phenotype/v1:" + pointer).encode()).hexdigest()[:24]
    if isinstance(value, dict):
        kind, payload = "object", b"{"
    elif isinstance(value, list):
        kind, payload = "array", b"["
    else:
        kind = {
            str: "string",
            bool: "boolean",
            int: "integer",
            float: "number",
            type(None): "null",
        }[type(value)]
        payload = encode(value)
    yield name, parent, key, pointer, kind, payload
    if kind in ("array", "object"):
        children = enumerate(value) if kind == "array" else value.items()
        for child_key, child in children:
            token = str(child_key).replace("~", "~0").replace("/", "~1")
            yield from bindings(child, pointer + "/" + token, name, child_key)


def write_gnn(source, output):
    digest = sha256(encode(source)).hexdigest()
    print(
        """# Phenotype data

## GNNSection
ActInfPOMDP

## GNNVersionAndFlags
GNN v1

## ModelName
Phenotype deterministic bindings

## ModelAnnotation
Typed JSON tree with ordered UTF-8 payloads.

## StateSpaceBlock""",
        file=output,
    )
    seen = set()
    for name, _, _, _, _, payload in bindings(source):
        if name in seen:
            raise ValueError("Duplicate variable identity")
        seen.add(name)
        print(f"{name}[{len(payload)},type=int]", file=output)
    print("document[1,type=int]\n\n## Connections", file=output)
    for name, parent, *_ in bindings(source):
        print(f"{name}>{'document' if parent == '-' else parent}", file=output)
    print("\n## InitialParameterization", file=output)
    for name, _, _, _, _, payload in bindings(source):
        print(name + "={" + ",".join(map(str, payload)) + "}", file=output)
    print(
        f"""
## Equations
document=assemble_and_verify(root)

## Time
Static

## ActInfOntologyAnnotation
document=Output

## Footer
phenotype-fields-v1 {digest}""",
        file=output,
    )
    for name, parent, key, pointer, kind, _ in bindings(source):
        print(
            name,
            parent,
            kind,
            encode(key).hex(),
            pointer.encode().hex() or "-",
            file=output,
        )
