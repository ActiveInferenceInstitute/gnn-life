"""Read ontology term projections while preserving each original artifact."""

from base64 import b64encode
from hashlib import sha256
import json
import re
from xml.etree import ElementTree


OBO_IRI = "http://purl.obolibrary.org/obo/"
OWL = "{http://www.w3.org/2002/07/owl#}"
RDF = "{http://www.w3.org/1999/02/22-rdf-syntax-ns#}"
RDFS = "{http://www.w3.org/2000/01/rdf-schema#}"


def _curie(identifier):
    if identifier.startswith((OBO_IRI, OBO_IRI.replace("http:", "https:"))):
        suffix = identifier.rsplit("/", 1)[-1]
        return suffix.replace("_", ":", 1)
    return identifier


def _read_graphs(data):
    graphs = json.loads(data)["graphs"]
    terms, relations = [], []
    for graph in graphs:
        for node in graph.get("nodes", []):
            if node.get("type", "CLASS") != "CLASS":
                continue
            metadata = node.get("meta", {})
            terms.append({
                "id": _curie(node["id"]), "label": node.get("lbl"), "graph": graph["id"],
                "definition": metadata.get("definition"), "synonyms": metadata.get("synonyms", []),
                "deprecated": metadata.get("deprecated", False),
            })
        for edge in graph.get("edges", []):
            relations.append({"subject": _curie(edge["sub"]), "predicate": _curie(edge["pred"]),
                              "object": _curie(edge["obj"]), "graph": graph["id"]})
    return terms, relations, ["Only graph nodes, metadata and explicit edges are indexed. Axioms stay in the source."]


def _read_obo(data):
    terms, relations = [], []
    for stanza in re.split(r"(?m)^\[", data.decode("utf-8"))[1:]:
        header, _, lines = stanza.partition("\n")
        if header.strip() != "Term]":
            continue
        tags = {}
        for line in lines.splitlines():
            key, separator, value = line.partition(": ")
            if separator:
                tags.setdefault(key, []).append(value)
        identifier = tags["id"][0].split()[0]
        terms.append({"id": identifier, "label": tags.get("name", [None])[0],
                      "definition": tags.get("def", [None])[0], "synonyms": tags.get("synonym", []),
                      "deprecated": tags.get("is_obsolete", ["false"])[0] == "true"})
        for target in tags.get("is_a", []):
            relations.append({"subject": identifier, "predicate": "is_a", "object": target.split()[0]})
        for target in tags.get("relationship", []):
            predicate, obj, *_ = target.split()
            relations.append({"subject": identifier, "predicate": predicate, "object": obj})
    return terms, relations, ["Only Term stanzas and explicit is_a and relationship tags are indexed."]


def _read_owl(data):
    if b"<!doctype" in data.lower().replace(b"\0", b""):
        raise ValueError("XML DTDs are unsupported")
    root = ElementTree.fromstring(data)
    if root.tag != RDF + "RDF":
        raise ValueError("only OWL RDF/XML serialization is supported")
    terms, relations = [], []
    for node in root.findall(OWL + "Class"):
        iri = node.get(RDF + "about")
        if not iri:
            continue
        identifier = _curie(iri)
        terms.append({"id": identifier, "label": node.findtext(RDFS + "label"),
                      "deprecated": node.findtext(OWL + "deprecated") == "true"})
        for edge in node.findall(RDFS + "subClassOf"):
            target = edge.get(RDF + "resource")
            if target:
                relations.append({"subject": identifier, "predicate": "is_a", "object": _curie(target)})
    return terms, relations, ["Only named OWL class declarations and named subclass edges are indexed. "
                              "Imports, logical axioms and reasoning require a separate tool."]


READERS = {"obographs": _read_graphs, "obo": _read_obo, "owl-rdfxml": _read_owl}


def index(source, encoding, *, version, license_id, source_url):
    if not all(isinstance(value, str) and value.strip() for value in (version, license_id, source_url)):
        raise ValueError("supply ontology version, license and source URL")
    terms, relationships, limitations = READERS[encoding](source)
    return {
        "ontology": {"version": version, "license": license_id, "source_url": source_url,
                     "encoding": encoding, "sha256": sha256(source).hexdigest()},
        "terms": terms,
        "relations": relationships,
        "limitations": limitations,
        "source_base64": b64encode(source).decode("ascii"),
    }
