"""Measure field OCR on a published KiCad schematic image at reduced resolution."""

import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.review_raster_rc import read_field, source_label_reader


SOURCE_SHA256 = "d861b31e56d87ae8ae02f956c4debf2a22af8ade55fc1414e879b6d3a912da58"
# Coordinates measured on the published PNG, expressed on a 1000 px-wide grid.
FIELDS = (
    ("C2", (628, 9, 657, 24), r"C[0-9]+", "C0123456789"),
    ("100pF", (620, 23, 665, 38), r"[0-9]+pF", "0123456789pF"),
    ("R5", (629, 83, 655, 99), r"R[0-9]+", "R0123456789"),
    ("100k", (623, 97, 662, 112), r"[0-9]+k", "0123456789kK"),
)


def measure(source):
    if hashlib.sha256(source.read_bytes()).hexdigest() != SOURCE_SHA256:
        raise ValueError("Use the pinned upstream LPG_VCA.png.")
    with Image.open(source) as original:
        image = original.convert("RGBA")
        background = Image.new("RGBA", image.size, "white")
        background.alpha_composite(image)
        preview = background.convert("L").resize(
            (1000, round(image.height * 1000 / image.width)), Image.Resampling.LANCZOS)
    for dpi in (144, 96, 72):
        ratio = dpi / 144
        native = preview.resize(tuple(round(size * ratio) for size in preview.size), Image.Resampling.LANCZOS)
        scan = native.resize(preview.size, Image.Resampling.BICUBIC)
        for expected, bounds, pattern, alphabet in FIELDS:
            pattern = re.compile(pattern)
            result = read_field(scan, bounds, pattern, alphabet)
            field = {"effective_dpi": dpi, "expected": expected, "box": bounds,
                     "matches": result["candidate"] == expected, **result}
            if dpi < 144:
                reader, scales = source_label_reader(preview.size, dpi)
                readings = [{"scale": scale, **reader(native, bounds, pattern, alphabet,
                                                       rotation=0, scale=scale)}
                            for scale in scales]
                first, second = (reading["candidate"] for reading in readings)
                candidate = first if first == second else None
                field["source_crop"] = {"candidate": candidate, "matches": candidate == expected,
                                        "readings": readings}
            yield field


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="Pinned upstream LPG_VCA.png")
    args = parser.parse_args()
    print(json.dumps(list(measure(args.source)), indent=2))
