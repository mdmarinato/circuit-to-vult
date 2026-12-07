"""Evaluate CircuitNet-style component proposals without classifier weights."""

import argparse
import json
from pathlib import Path

import cv2
import numpy as np
from skimage.morphology import skeletonize

from raster_rc_geometry import locate_symbols


def propose_components(image, scale=1.0):
    # CircuitNet object_detection.ipynb at 7cbc99b: blur, adaptive threshold,
    # skeleton, elliptical closing, erosion, then contour size filtering.
    blur = max(1, round(5 * scale)) | 1
    block = max(3, round(27 * scale)) | 1
    closing = max(1, round(50 * scale))
    erosion = max(1, round(3 * scale)) | 1
    blurred = cv2.GaussianBlur(image, (blur, blur), 0)
    ink = cv2.adaptiveThreshold(blurred, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                                cv2.THRESH_BINARY_INV, block, 10)
    skeleton = skeletonize(ink != 0).astype(np.uint8)
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (closing, closing))
    closed = cv2.morphologyEx(skeleton, cv2.MORPH_CLOSE, kernel)
    blobs = cv2.erode(closed, np.ones((erosion, erosion), np.uint8))
    contours, _ = cv2.findContours(blobs, cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)
    boxes = (cv2.boundingRect(contour) for contour in contours)
    return sorted((x, y, width, height) for x, y, width, height in boxes if max(width, height) > 64 * scale)


def score(boxes, expected, labels=None):
    """Greedily match each box and body once, in descending IoU order."""
    candidates = []
    best = dict.fromkeys(expected, 0.0)
    for index, (x, y, width, height) in enumerate(boxes):
        for ref, (left, top, right, bottom) in expected.items():
            if labels is not None and labels[index] != ref[0]:
                continue
            overlap = max(0, min(x + width, right) - max(x, left)) * max(
                0, min(y + height, bottom) - max(y, top)
            )
            union = width * height + (right - left) * (bottom - top) - overlap
            iou = overlap / union
            best[ref] = max(best[ref], iou)
            candidates.append((iou, index, ref))
    matched, used = {}, set()
    for iou, index, ref in sorted(candidates, reverse=True):
        if iou >= 0.5 and ref not in matched and index not in used:
            matched[ref] = round(iou, 3)
            used.add(index)
    return {"best_iou": {ref: round(iou, 3) for ref, iou in best.items()},
            "matched_iou": matched, "missed": sorted(expected.keys() - matched.keys()),
            "unmatched_proposals": len(boxes) - len(used)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("benchmark", type=Path, help="Directory from build_raster_bench.py")
    parser.add_argument("--geometry", action="store_true", help="Use IEC symbol geometry.")
    parser.add_argument("--normalize-dpi", action="store_true",
                        help="Scale pixel parameters relative to 144 DPI.")
    args = parser.parse_args()
    rows = json.loads((args.benchmark / "manifest.json").read_text())
    for row in rows:
        image = cv2.imread(str(args.benchmark / row["image"]), cv2.IMREAD_GRAYSCALE)
        if image is None:
            raise ValueError(f"Could not read {row['image']}")
        scale = row["dpi"] / 144 if args.normalize_dpi else 1.0
        labels = None
        if args.geometry:
            detections = locate_symbols(image, row["dpi"])
            labels = [kind for kind, _ in detections]
            boxes = [box for _, box in detections]
        else:
            boxes = propose_components(image, scale)
        print(json.dumps({"image": row["image"], "dpi": row["dpi"],
                          "expected_components": len(row["expected_values_si"]),
                          "boxes_xywh": boxes, "labels": labels,
                          "body_score": score(boxes, row["symbol_boxes_xyxy"], labels)
                          if "symbol_boxes_xyxy" in row else None}))
