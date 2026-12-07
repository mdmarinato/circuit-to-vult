"""Compare legacy PDF component candidates with a reference component inventory."""

import argparse
from collections import defaultdict
import json
from pathlib import Path


def compare(reference, extraction):
    expected = reference["components"]
    candidates = defaultdict(list)
    for part in extraction["componentes"]:
        candidates[part["designador"].strip().upper()].append(part.get("valor"))

    def normalized(value):
        return "".join(value.split()).casefold() if isinstance(value, str) else None

    matched = expected.keys() & candidates.keys()
    duplicates = {ref: values for ref, values in candidates.items() if len(values) > 1}
    mismatches = {}
    for ref in sorted(matched - duplicates.keys()):
        actual = candidates[ref][0]
        value = expected[ref]["value"]
        if normalized(actual) != normalized(value):
            mismatches[ref] = {"expected": value, "extracted": actual}

    return {
        "reference_count": len(expected),
        "candidate_count": sum(map(len, candidates.values())),
        "matched_designators": len(matched),
        "designator_recall": len(matched) / len(expected) if expected else None,
        "designator_precision": len(matched) / len(candidates) if candidates else None,
        "matched_values": len(matched - duplicates.keys() - mismatches.keys()),
        "missing": sorted(expected.keys() - candidates.keys()),
        "unexpected": sorted(candidates.keys() - expected.keys()),
        "duplicates": duplicates,
        "value_mismatches": mismatches,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path)
    parser.add_argument("extraction", type=Path)
    args = parser.parse_args()
    reference = json.loads(args.reference.read_text(encoding="utf-8"))
    extraction = json.loads(args.extraction.read_text(encoding="utf-8"))
    print(json.dumps(compare(reference, extraction), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
