"""Evaluate CircuitNet-style component proposals without classifier weights."""

import argparse
import json
from pathlib import Path

import cv2
import numpy as np
from skimage.morphology import skeletonize


def propose_components(image):
    # CircuitNet object_detection.ipynb at 7cbc99b: blur, adaptive threshold,
    # skeleton, elliptical closing, erosion, then contour size filtering.
    blurred = cv2.GaussianBlur(image, (5, 5), 0)
    ink = cv2.adaptiveThreshold(blurred, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                                cv2.THRESH_BINARY_INV, 27, 10)
    skeleton = skeletonize(ink != 0).astype(np.uint8)
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (50, 50))
    closed = cv2.morphologyEx(skeleton, cv2.MORPH_CLOSE, kernel)
    blobs = cv2.erode(closed, np.ones((3, 3), np.uint8))
    contours, _ = cv2.findContours(blobs, cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)
    boxes = (cv2.boundingRect(contour) for contour in contours)
    return sorted((x, y, width, height) for x, y, width, height in boxes if max(width, height) > 64)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("benchmark", type=Path, help="Directory from build_raster_bench.py")
    args = parser.parse_args()
    rows = json.loads((args.benchmark / "manifest.json").read_text())
    for row in rows:
        image = cv2.imread(str(args.benchmark / row["image"]), cv2.IMREAD_GRAYSCALE)
        if image is None:
            raise ValueError(f"Could not read {row['image']}")
        boxes = propose_components(image)
        print(json.dumps({"image": row["image"], "dpi": row["dpi"],
                          "expected_components": len(row["expected_values_si"]),
                          "boxes_xywh": boxes}))
