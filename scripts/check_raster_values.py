"""Read optional OCR value candidates beside located raster RC symbols."""

import argparse
import json
from pathlib import Path
import re
import subprocess

import cv2
import numpy as np

from raster_rc_geometry import locate_symbols

VALUE = re.compile(r"(?:\d+(?:\.\d+)?|\.\d+)[kmunp]")


def read_line(image, bounds, dpi, rotation=0, mode=7):
    left, top, right, bottom = bounds
    crop = image[max(0, top):bottom, max(0, left):right]
    if not crop.size:
        return ""
    if rotation:
        crop = np.rot90(crop, rotation)
    if dpi < 300:
        scale = 300 / dpi
        crop = cv2.resize(crop, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)
    crop = np.pad(crop, 15, constant_values=255)
    encoded, data = cv2.imencode(".png", crop)
    if not encoded:
        raise ValueError("Could not encode the OCR crop.")
    result = subprocess.run(
        ["tesseract", "stdin", "stdout", "--psm", str(mode), "-c",
         "tessedit_char_whitelist=0123456789.kKmunpRC"],
        input=data.tobytes(), capture_output=True, check=True, timeout=15,
    )
    return result.stdout.decode().strip()


def value_candidates(image, dpi):
    """Return OCR evidence, retaining unresolved and conflicting readings."""
    unit = dpi / 72
    for kind, (x, y, width, height) in locate_symbols(image, dpi):
        right = x + width
        middle_y = y + height / 2
        # Typical KiCad field placements beside the body or just above it.
        crops = [
            (right - unit, middle_y - unit, right + 15 * unit, middle_y + 5 * unit),
            (x - 5 * unit, y - 5.5 * unit, right + 8 * unit, y + 0.25 * unit),
        ]
        readings = []
        for crop in crops:
            bounds = [round(point) for point in crop]
            text = read_line(image, bounds, dpi)
            readings.append({"box_xyxy": bounds, "text": text})
        suffixes = "k" if kind == "R" else "munp"

        def plausible_values():
            return {token for row in readings for token in row["text"].replace("K", "k").split()
                    if VALUE.fullmatch(token) and token[-1] in suffixes}

        plausible = plausible_values()
        if not plausible and dpi >= 144:
            # Rotated fields can extend farther above the body. Parse whole
            # OCR tokens so overlapping designators cannot become values.
            above = [round(point) for point in
                     (x, y - 21 * unit, right, y - 0.5 * unit)]
            for rotation in (1, 3):
                text = read_line(image, above, dpi, rotation=rotation, mode=11)
                readings.append({"box_xyxy": above, "rotation_degrees_ccw": rotation * 90,
                                 "text": text})
            plausible = plausible_values()
        yield {"kind": kind, "body_xywh": [x, y, width, height], "readings": readings,
               "value_candidate": next(iter(plausible)) if len(plausible) == 1 else None}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("benchmark", type=Path)
    args = parser.parse_args()
    manifest = json.loads((args.benchmark / "manifest.json").read_text())
    for row in manifest:
        image = cv2.imread(str(args.benchmark / row["image"]), cv2.IMREAD_GRAYSCALE)
        if image is None:
            raise ValueError(f"Could not read {row['image']}")
        print(json.dumps({"image": row["image"], "dpi": row["dpi"],
                          "components": list(value_candidates(image, row["dpi"]))}))
