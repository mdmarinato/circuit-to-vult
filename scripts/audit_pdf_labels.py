"""Locate schematic label candidates and compare them with a reviewed inventory."""

import argparse
import csv
from hashlib import sha256
from io import StringIO
import json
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


def audit(pdf, reference, dpi):
    digest = sha256(pdf.read_bytes()).hexdigest()
    if digest != reference.get("pdf_sha256", reference.get("sha256")):
        raise ValueError("Reference inventory belongs to a different PDF")
    expected = reference["components"].keys() if "components" in reference else reference["values"].keys()
    scope = "bom_inventory" if "components" in reference else "annotated_crop"
    by_method = {"native": {}, "ocr": {}} if dpi else {"native": {}}
    with pdfplumber.open(pdf) as document:
        for page in document.pages:
            if scope == "annotated_crop" and page.page_number != reference["page"]:
                continue
            native = (
                (word["text"], [word[key] for key in ("x0", "top", "x1", "bottom")], None)
                for word in page.extract_words()
            )
            sources = {"native": native}
            if dpi:
                sources["ocr"] = ocr_words(pdf, page, dpi)
            for method, words in sources.items():
                for raw, bbox, confidence in words:
                    ref = raw.upper()
                    if not DESIGNATOR.fullmatch(ref):
                        continue
                    if scope == "annotated_crop":
                        x, y = (bbox[0] + bbox[2]) / 2, (bbox[1] + bbox[3]) / 2
                        x0, y0, x1, y1 = reference["bbox"]
                        if not (x0 <= x <= x1 and y0 <= y <= y1):
                            continue
                    by_method[method].setdefault(ref, []).append({
                        "page": page.page_number, "bbox": bbox, "confidence": confidence,
                    })
    return {
        "pdf_sha256": digest,
        "reference_scope": scope,
        "reference_designators": len(expected),
        "ocr_dpi": dpi,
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
    parser.add_argument("--ocr-dpi", type=int, choices=(150, 300, 600))
    args = parser.parse_args()
    try:
        reference = json.loads(args.reference.read_text(encoding="utf-8"))
        result = audit(args.pdf, reference, args.ocr_dpi)
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        parser.exit(1, f"Cannot audit PDF labels: {exc}\n")
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
