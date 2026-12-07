"""Check manually traced RC wire spans on a scan and emit the reviewed netlist."""

import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

import numpy as np
import pdfplumber

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from converter import analyze_netlist
from circuit2vult.triage import summarize_page


def check_span(ink, start, end, name):
    """Require dark pixels at every sample along an orthogonal span."""
    x0, y0 = start
    x1, y1 = end
    if y0 == y1 and x0 != x1:
        left, right = sorted((x0, x1))
        band = ink[max(0, y0 - 1):y0 + 2, left:right + 1]
        samples = band.any(axis=0)
    elif x0 == x1 and y0 != y1:
        top, bottom = sorted((y0, y1))
        band = ink[top:bottom + 1, max(0, x0 - 1):x0 + 2]
        samples = band.any(axis=1)
    else:
        raise ValueError(f"{name}: trace each span horizontally or vertically.")
    if not samples.all():
        raise ValueError(f"{name}: {int((~samples).sum())} preview pixels without ink.")


def review(pdf, annotation):
    reference = hashlib.sha256(pdf.read_bytes()).hexdigest()
    if annotation["pdf_sha256"] != reference:
        raise ValueError("The review belongs to a different PDF.")
    parts = annotation["components"]
    if sorted(part["id"][:1] for part in parts) != ["C", "R"]:
        raise ValueError("The review requires one resistor and one capacitor.")
    with pdfplumber.open(pdf) as doc:
        if len(doc.pages) != 1:
            raise ValueError("Supply a single-page raster PDF.")
        page = doc.pages[0]
        if summarize_page(page, page.extract_text())["kind"] != "raster":
            raise ValueError("Supply a single-page raster PDF.")
        if not 0 < max(page.width, page.height) <= 1200:
            raise ValueError("The scanned page exceeds the review size limit.")
        ink = np.asarray(page.to_image(resolution=144, antialias=True).original.convert("L")) < 190

    anchors = {}
    terminals = set()
    lines = []
    height, width = ink.shape
    for part in parts:
        name, value, pins = part["id"], part["value"], part["pins"]
        if (not re.fullmatch(r"[RC][0-9]+", name)
                or not re.fullmatch(r"\d+(?:\.\d+)?(?:meg|[kmunp])?", value) or len(pins) != 2):
            raise ValueError("Each reviewed component needs an RC reference, value and two pins.")
        nodes = []
        for index, pin in enumerate(pins, 1):
            label, points = pin["net"], pin["path"]
            pin_name = f"{name}.{index}"
            if label not in ("in", "out", "0") or len(points) < 2:
                raise ValueError(f"{pin_name}: specify a path to an IN, OUT or ground anchor.")
            for x, y in points:
                if type(x) is not int or type(y) is not int or not (0 <= x < width and 0 <= y < height):
                    raise ValueError(f"{pin_name}: a point is outside the preview.")
            start, end = tuple(points[0]), tuple(points[-1])
            if start in terminals:
                raise ValueError(f"{pin_name}: choose a distinct component terminal.")
            terminals.add(start)
            if anchors.setdefault(label, end) != end:
                raise ValueError(f"{pin_name}: paths on the same net must share an anchor.")
            for a, b in zip(points, points[1:]):
                check_span(ink, a, b, pin_name)
            nodes.append(label)
        lines.append(" ".join((name, *nodes, value)))
    if len(anchors) != len(set(anchors.values())):
        raise ValueError("Each net must have a distinct anchor.")
    netlist = "\n".join(lines) + "\n"
    return netlist, analyze_netlist(netlist.encode())["source"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", type=Path)
    parser.add_argument("review", type=Path)
    parser.add_argument("--vult", action="store_true", help="Print Vult instead of a netlist.")
    args = parser.parse_args()
    try:
        netlist, vult = review(args.pdf, json.loads(args.review.read_text()))
    except (KeyError, OSError, TypeError, ValueError) as exc:
        parser.exit(1, f"Review blocked: {exc}\n")
    print(vult if args.vult else netlist, end="")


if __name__ == "__main__":
    main()
