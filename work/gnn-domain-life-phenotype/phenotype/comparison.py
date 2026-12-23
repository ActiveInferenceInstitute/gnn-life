"""Compare two explicitly selected entity–quality measurements."""

from .model import apply, nonempty


def compare(left, right, mapping):
    if left["taxon_id"] == right["taxon_id"]:
        raise ValueError("Comparison requires two different taxa")
    if mapping["relation"] != "shared_quality" or not all(
        nonempty(mapping[key]) for key in ("source", "version", "quality_id")
    ):
        raise ValueError("Require a versioned shared-quality mapping")
    sides = []
    for label, packet in (("left", left), ("right", right)):
        binding = mapping[label]
        if binding["taxon_id"] != packet["taxon_id"]:
            raise ValueError(f"Mapping taxon differs for {label} subject")
        term = binding["term_id"]
        findings = [item for item in packet["findings"] if item["term_id"] == term]
        if not findings or any(
            item.get("entity_quality", {}).get("entity_id") != binding["entity_id"]
            or item.get("entity_quality", {}).get("quality_id") != mapping["quality_id"]
            for item in findings
        ):
            raise ValueError(
                f"Missing or incompatible entity–quality observation for {label}"
            )
        inference = next(
            (
                result
                for result in apply(packet)["phenotype_inference"].values()
                if result["term_id"] == term
            ),
            None,
        )
        if inference is None:
            raise ValueError(f"No standalone model for {label} trait")
        sides.append(
            {"subject_id": packet["subject_id"], **binding, "inference": inference}
        )
    return {
        "relation": "shared_quality",
        "quality_id": mapping["quality_id"],
        "source": mapping["source"],
        "version": mapping["version"],
        "left": sides[0],
        "right": sides[1],
    }
