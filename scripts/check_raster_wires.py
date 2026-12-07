"""Probe whether raster Hough proposals bridge a known open KiCad pin."""

import argparse
import json
from pathlib import Path

import cv2
import numpy as np
from skimage.morphology import skeletonize
from skimage.transform import probabilistic_hough_line


def trace_candidates(image, gap):
    # Axis-aligned Hough search, as in Kelly's CircuitSchematicImageInterpreter.
    segments = probabilistic_hough_line(
        skeletonize(image < 190), threshold=6, line_length=5, line_gap=gap,
        theta=np.array([0, np.pi / 2]), rng=0,
    )
    # A proposed segment must have original ink at each longitudinal sample.
    # Inspect the immediate cross-section to tolerate stroke rasterization.
    supported = []
    ink = image < 190
    for (x1, y1), (x2, y2) in segments:
        if x1 == x2:
            bands = ink[min(y1, y2):max(y1, y2) + 1, max(0, x1 - 1):x1 + 2]
            complete = np.all(np.any(bands, axis=1))
        elif y1 == y2:
            bands = ink[max(0, y1 - 1):y1 + 2, min(x1, x2):max(x1, x2) + 1]
            complete = np.all(np.any(bands, axis=0))
        else:
            continue
        if complete:
            supported.append(((x1, y1), (x2, y2)))
    return segments, supported


def spans_pin_gap(segments, axis, limit, tolerance):
    return any(x1 == x2 and abs(x1 - axis) <= tolerance and min(y1, y2) <= limit[0]
               and max(y1, y2) >= limit[1] for (x1, y1), (x2, y2) in segments)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("benchmark", type=Path)
    args = parser.parse_args()
    rows = json.loads((args.benchmark / "manifest.json").read_text())
    for row in rows:
        if row["image"] not in ("open-pin.png", "high-pass.png"):
            continue
        dpi = row["dpi"]
        scale = dpi / 72
        left, top, *_ = row["crop_pdf_points"]
        axis = round((410.4 - left) * scale)
        limit = [round((point - top) * scale) for point in (276.5, 281)]
        image = cv2.imread(str(args.benchmark / row["image"]), cv2.IMREAD_GRAYSCALE)
        if image is None:
            raise ValueError(f"Could not read {row['image']}")
        for gap in (1, round(5 * scale)):
            segments, supported = trace_candidates(image, gap)
            print(json.dumps({"image": row["image"], "dpi": dpi, "gap_pixels": gap,
                              "proposed_join": spans_pin_gap(segments, axis, limit, scale),
                              "ink_supported_join": spans_pin_gap(supported, axis, limit, scale)}))
