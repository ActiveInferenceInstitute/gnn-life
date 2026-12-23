"""Local command-line entry points."""

import argparse
import json
from pathlib import Path
import sys
from xml.etree.ElementTree import ParseError

from .comparison import compare
from .exchange import export_phenopacket, import_phenopacket
from .fields import write_gnn
from .spec import CATALOG, load_model
from .model import MODELS, apply
from .ontology import READERS, index
from .probability import (
    iter_cases,
    iter_document_cases,
    iter_packet_cases,
    subclass_case,
    summary,
)


def read_json(path):
    def unique(entries):
        result = {}
        for key, value in entries:
            if key in result:
                raise ValueError("Duplicate JSON field")
            result[key] = value
        return result

    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for command in ("apply", "import-phenopacket", "export-phenopacket", "bind"):
        subparser = commands.add_parser(command)
        subparser.add_argument("file", type=Path)
        if command == "apply":
            subparser.add_argument(
                "--model", action="append", default=[], metavar="NAME=FILE"
            )
    infer = commands.add_parser("infer")
    infer.add_argument("model", choices=sorted(MODELS))
    infer.add_argument("file", type=Path, nargs="?")
    comparison = commands.add_parser("compare")
    for field in ("left", "right", "mapping"):
        comparison.add_argument(field, type=Path)
    ontology = commands.add_parser("ontology")
    ontology.add_argument("file", type=Path)
    ontology.add_argument("--encoding", required=True, choices=READERS)
    for field in ("version", "license", "source-url"):
        ontology.add_argument("--" + field, required=True)
    probability = commands.add_parser("probability-inventory")
    probability.add_argument(
        "--source",
        action="append",
        choices=("hp", "dpo", "hao", "pato", "upheno", "phenopacket"),
    )
    probability.add_argument("--summary", action="store_true")
    packet_probability = commands.add_parser("probability-packet")
    packet_probability.add_argument("file", type=Path)
    packet_probability.add_argument("--subclass", nargs=2, metavar=("CHILD", "PARENT"))
    document_probability = commands.add_parser("probability-document")
    document_probability.add_argument("file", type=Path)
    document_probability.add_argument(
        "--root", choices=("Phenopacket", "Family", "Cohort"), default="Phenopacket"
    )
    args = parser.parse_args()
    try:
        match args.command:
            case "apply":
                catalog = CATALOG.copy()
                used = set()
                for item in args.model:
                    name, filename = item.split("=", 1)
                    if not name.isidentifier() or name in used:
                        raise ValueError("Expected unique model name")
                    used.add(name)
                    catalog[name] = load_model(filename)
                result = apply(read_json(args.file), catalog)
            case "bind":
                write_gnn(read_json(args.file), sys.stdout)
                return
            case "infer":
                path = (
                    args.file
                    or Path(__file__).with_name("fixtures") / f"{args.model}.json"
                )
                packet = read_json(path)
                if packet.get("taxon_id") != MODELS[args.model][0]:
                    raise ValueError("model taxon and subject taxon differ")
                result = apply(packet)["phenotype_inference"][args.model]
            case "import-phenopacket":
                result = import_phenopacket(read_json(args.file))
            case "export-phenopacket":
                result = export_phenopacket(read_json(args.file))
            case "compare":
                result = compare(
                    read_json(args.left), read_json(args.right), read_json(args.mapping)
                )
            case "ontology":
                result = index(
                    args.file.read_bytes(),
                    args.encoding,
                    version=args.version,
                    license_id=args.license,
                    source_url=args.source_url,
                )
            case "probability-inventory":
                if args.summary:
                    result = summary(args.source)
                else:
                    write_cases(iter_cases(args.source))
                    return
            case "probability-packet":
                packet = read_json(args.file)
                if args.subclass:
                    write_cases((subclass_case(packet, *args.subclass),))
                else:
                    write_cases(iter_packet_cases(packet))
                return
            case "probability-document":
                write_cases(
                    iter_document_cases(
                        read_json(args.file), f"org.phenopackets.schema.v2.{args.root}"
                    )
                )
                return
        json.dump(result, sys.stdout, indent=2, allow_nan=False)
        print()
    except (
        OSError,
        ValueError,
        KeyError,
        AttributeError,
        TypeError,
        ParseError,
    ) as error:
        parser.exit(2, f"phenotype: {error}\n")


def write_cases(rows):
    for row in rows:
        print(json.dumps(row, allow_nan=False, separators=(",", ":")))


if __name__ == "__main__":
    main()
