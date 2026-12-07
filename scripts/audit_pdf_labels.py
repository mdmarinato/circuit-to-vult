"""Locate schematic label candidates and compare them with a reviewed inventory."""

import argparse
import csv
from hashlib import sha256
from io import StringIO
import json
from math import hypot
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory

import pdfplumber


DESIGNATOR = re.compile(r"[A-Z]{1,4}[0-9]+")


def ocr_words(pdf, page, dpi):
    with TemporaryDirectory() as directory:
        image = Path(directory) / "page"
        subprocess.run(
            ["pdftoppm", "-f", str(page.page_number), "-l", str(page.page_number),
             "-r", str(dpi), "-gray", "-singlefile", str(pdf), str(image)],
            check=True, capture_output=True, timeout=60,
        )
        tsv = subprocess.run(
            ["tesseract", str(image.with_suffix(".pgm")), "stdout", "--psm", "11", "tsv"],
            check=True, capture_output=True, text=True, timeout=60,
        ).stdout
    rows = list(csv.DictReader(StringIO(tsv), delimiter="\t"))
    frame = rows[0]
    x_scale = page.width / int(frame["width"])
    y_scale = page.height / int(frame["height"])
    for row in rows:
        if not row["text"] or row["level"] != "5":
            continue
        left, top, width, height = (int(row[key]) for key in ("left", "top", "width", "height"))
        yield row["text"], [left * x_scale, top * y_scale,
                            (left + width) * x_scale, (top + height) * y_scale], float(row["conf"])


def nearby_words(anchor, words, radius):
    """Rank nearby word boxes by edge distance in PDF points."""
    ax0, ay0, ax1, ay1 = anchor
    ranked = []
    for text, bbox, confidence in words:
        if bbox == anchor:
            continue
        x0, y0, x1, y1 = bbox
        distance = hypot(max(ax0 - x1, x0 - ax1, 0), max(ay0 - y1, y0 - ay1, 0))
        if distance <= radius:
            ranked.append({"text": text, "bbox": bbox, "confidence": confidence,
                           "distance_pt": distance})
    return sorted(ranked, key=lambda item: (item["distance_pt"], item["bbox"], item["text"]))[:5]


def audit(pdf, reference, resolutions=(), value_radius=None):
    digest = sha256(pdf.read_bytes()).hexdigest()
    if digest != reference.get("pdf_sha256", reference.get("sha256")):
        raise ValueError("Reference inventory belongs to a different PDF")
    values = ({ref: part["value"] for ref, part in reference["components"].items()}
              if "components" in reference else reference["values"])
    expected = values.keys()
    scope = "bom_inventory" if "components" in reference else "annotated_crop"
    resolutions = tuple(dict.fromkeys(resolutions))
    by_method = {"native": {}, **{f"ocr_{dpi}": {} for dpi in resolutions}}
    with pdfplumber.open(pdf) as document:
        for page in document.pages:
            if scope == "annotated_crop" and page.page_number != reference["page"]:
                continue
            native = (
                (word["text"], [word[key] for key in ("x0", "top", "x1", "bottom")], None)
                for word in page.extract_words()
            )
            sources = {"native": native}
            sources.update({f"ocr_{dpi}": ocr_words(pdf, page, dpi) for dpi in resolutions})
            for method, words in sources.items():
                page_words = list(words)
                for raw, bbox, confidence in page_words:
                    ref = raw.upper()
                    if not DESIGNATOR.fullmatch(ref):
                        continue
                    if scope == "annotated_crop":
                        x, y = (bbox[0] + bbox[2]) / 2, (bbox[1] + bbox[3]) / 2
                        x0, y0, x1, y1 = reference["bbox"]
                        if not (x0 <= x <= x1 and y0 <= y <= y1):
                            continue
                    hit = {"page": page.page_number, "bbox": bbox, "confidence": confidence}
                    if value_radius is not None and ref in expected:
                        alternatives = nearby_words(bbox, page_words, value_radius)
                        target = "".join(values[ref].split()).casefold()
                        hit["nearby_words"] = alternatives
                        hit["reference_value"] = values[ref]
                        hit["reference_match_ranks"] = [
                            rank for rank, word in enumerate(alternatives, 1)
                            if "".join(word["text"].split()).casefold() == target
                        ]
                    by_method[method].setdefault(ref, []).append(hit)
    methods_by_candidate = {}
    for method, candidates in by_method.items():
        for candidate in candidates:
            methods_by_candidate.setdefault(candidate, []).append(method)
    return {
        "pdf_sha256": digest,
        "reference_scope": scope,
        "reference_designators": len(expected),
        "ocr_dpi": list(resolutions),
        "value_radius_pt": value_radius,
        "combined": {
            "matched": sorted(expected & methods_by_candidate.keys()),
            "missing": sorted(expected - methods_by_candidate.keys()),
            "unexpected_candidates": sorted(methods_by_candidate.keys() - expected),
            "methods_by_candidate": methods_by_candidate,
        },
        "methods": {
            method: {
                "matched": sorted(expected & candidates.keys()),
                "missing": sorted(expected - candidates.keys()),
                "unexpected_candidates": sorted(candidates.keys() - expected),
                "repeated_candidates": sorted(ref for ref, hits in candidates.items() if len(hits) > 1),
                "candidates": candidates,
            }
            for method, candidates in by_method.items()
        },
        "full_extraction_status": "unverified",
        "unverified": ["symbol_association", "values", "pins", "net_membership"],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", type=Path)
    parser.add_argument("reference", type=Path)
    parser.add_argument("--ocr-dpi", action="append", type=int, choices=(150, 300, 600),
                        default=[], help="OCR resolution in DPI. Repeat for independent passes.")
    parser.add_argument("--nearby-values", action="store_true",
                        help="Report up to five nearby words within 18 PDF points per reference label")
    args = parser.parse_args()
    try:
        reference = json.loads(args.reference.read_text(encoding="utf-8"))
        result = audit(args.pdf, reference, args.ocr_dpi, value_radius=18 if args.nearby_values else None)
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        parser.exit(1, f"Cannot audit PDF labels: {exc}\n")
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
