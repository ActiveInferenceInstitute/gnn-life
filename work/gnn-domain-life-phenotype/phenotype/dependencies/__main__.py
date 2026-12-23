"""Emit a JointFactors compiler input or a dependency ledger."""

import argparse
import json
from pathlib import Path
import sys

from . import (
    MODES,
    compile_graph,
    entity_quality_graph,
    packet_graph,
    assignment_graph,
    events_graph,
)
from .course import document_graph
from .ledger import dependency_rows, summary


def read(path):
    def unique(items):
        obj = dict(items)
        if len(obj) != len(items):
            raise ValueError("Duplicate input key")
        return obj

    return json.loads(path.read_bytes(), object_pairs_hook=unique)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(dest="operation", required=True)
    annotation = commands.add_parser("annotations")
    annotation.add_argument(
        "sources", nargs="+", choices=["hao", "pato", "upheno", "hp", "dpo"]
    )
    annotation.add_argument("--mode", choices=sorted(MODES), default="closures")
    annotation.add_argument("--likelihoods", type=Path)
    for op in ("graph", "packet", "document", "events"):
        child = commands.add_parser(op)
        child.add_argument("--query", action="append")
        child.add_argument("--mode", choices=sorted(MODES), default="joint")
        if op == "graph":
            child.add_argument("source", choices=("dpo", "hp"))
            child.add_argument(
                "--likelihoods",
                type=Path,
                help="JSON mapping trait ids to [absent,present] likelihood vectors",
            )
        else:
            child.add_argument("source", type=Path)
            if op == "events":
                child.add_argument(
                    "--asof", help="ISO instant with explicit UTC offset"
                )
            child.add_argument(
                "--audit", type=Path, help="Save evidence disposition separately"
            )
    commands.add_parser("entity-quality").add_argument("packets", type=Path, nargs="+")
    commands.add_parser("ledger").add_argument("--summary", action="store_true")
    args = cli.parse_args()

    try:
        if args.operation == "ledger":
            if args.summary:
                print(json.dumps(summary(), sort_keys=True))
            else:
                for row in dependency_rows():
                    print(json.dumps(row, sort_keys=True))
            return
        if args.operation == "graph":
            spec = compile_graph(
                args.source,
                queries=args.query,
                mode=args.mode,
                evidence=read(args.likelihoods) if args.likelihoods else None,
            )
        elif args.operation == "annotations":
            spec = assignment_graph(
                args.sources,
                mode=args.mode,
                evidence=read(args.likelihoods) if args.likelihoods else None,
            )
        elif args.operation == "entity-quality":
            spec = entity_quality_graph([read(p) for p in args.packets])
        else:
            compiler = {
                "packet": packet_graph,
                "document": document_graph,
                "events": events_graph,
            }[args.operation]
            spec, audit = compiler(
                read(args.source),
                queries=args.query or (),
                mode=args.mode,
                **({"asof": args.asof} if args.operation == "events" else {}),
            )
            if args.audit is not None:
                with args.audit.open("x") as f:
                    print(json.dumps(audit, sort_keys=True, indent=2), file=f)
            elif args.operation == "events":
                print(
                    json.dumps(
                        {
                            "windows": len(audit["windows"]),
                            "conflicts": len(audit["conflicts"]),
                            "ignored": len(audit["ignored"]),
                            "outside": len(audit["outside"]),
                        }
                    ),
                    file=sys.stderr,
                )
            else:
                print(
                    json.dumps(
                        {
                            "selected": len(audit["selected"]),
                            "withheld": len(audit["withheld"]),
                            "ignored": len(audit["ignored"]),
                            "issues": len(audit.get("issues", [])),
                        }
                    ),
                    file=sys.stderr,
                )
        print(
            json.dumps(
                {"kind": "traits", "spec": spec}, sort_keys=True, allow_nan=False
            )
        )
    except (ValueError, TypeError, KeyError, OSError) as exc:
        cli.error(str(exc))


if __name__ == "__main__":
    main()
