"""Read the finite, static one-trait GNN profile used in this project."""

from dataclasses import dataclass
from hashlib import sha256
import json
from math import isclose
from pathlib import Path
import re


@dataclass(frozen=True)
class Trait:
    taxon_id: str
    term_id: str
    likelihood: tuple[tuple[float, float], tuple[float, float]]
    prior: tuple[float, float]
    sha256: str


def _distribution(values):
    if (
        len(values) != 2
        or any(type(x) not in (int, float) or not 0 < x < 1 for x in values)
        or not isclose(sum(values), 1, rel_tol=0, abs_tol=1e-12)
    ):
        raise ValueError("Expected two positive probabilities summing to one")


def load_model(path):
    raw = Path(path).read_bytes()
    pieces = re.split(r"(?m)^## ([^\n]+)\n", raw.decode("utf-8"))
    sections = {}
    for name, body in zip(pieces[1::2], pieces[2::2], strict=True):
        if name in sections:
            raise ValueError(f"Repeated section {name}")
        sections[name] = body.strip()
    if (
        sections["Time"] != "Static"
        or sections["GNNSection"] != "ActInfPOMDP"
        or sections["GNNVersionAndFlags"] != "GNN v1"
    ):
        raise ValueError("Expected a static GNN v1 ActInfPOMDP")
    if sorted(sections["StateSpaceBlock"].splitlines()) != sorted(
        ["A[2,2,type=float]", "D[2,type=float]", "s[2,type=int]", "o[2,type=int]"]
    ):
        raise ValueError("Unsupported trait state space")
    if sorted(sections["Connections"].splitlines()) != sorted(["D>s", "s>o", "A>o"]):
        raise ValueError("Unsupported trait connections")
    binding = json.loads(sections["ModelAnnotation"])
    if binding["axes"] != ["present", "excluded"]:
        raise ValueError("Expected present, excluded axis order")
    taxon, term = binding["taxon_id"], binding["term_id"]
    if not re.fullmatch(r"NCBITaxon:[1-9][0-9]*", taxon) or not re.fullmatch(
        r"[A-Za-z][A-Za-z0-9_.-]*:[A-Za-z0-9_.-]+", term
    ):
        raise ValueError("Invalid trait binding")
    params = {}
    for line in sections["InitialParameterization"].splitlines():
        name, value = line.split("=", 1)
        if name not in {"A", "D"} or name in params:
            raise ValueError(f"Unexpected or repeated parameter {name}")
        params[name] = json.loads(value.replace("{", "[").replace("}", "]"))
    a, d = params["A"], params["D"]
    _distribution(d)
    if len(a) != 2 or any(len(row) != 2 for row in a):
        raise ValueError("Expected 2x2 observation likelihood")
    for column in zip(*a, strict=True):
        _distribution(column)
    return Trait(taxon, term, tuple(map(tuple, a)), tuple(d), sha256(raw).hexdigest())


STUDIES = Path(__file__).with_name("studies")
if not STUDIES.is_dir():
    STUDIES = Path(__file__).resolve().parents[1] / "studies"
CATALOG = {
    name: load_model(STUDIES / f"{name}.gnn.md")
    for name in ("human", "drosophila", "ant", "bee")
}
