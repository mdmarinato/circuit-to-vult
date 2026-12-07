"""Run the upstream trained SketchLogic gate detector as an optional raster bench."""

import argparse
import hashlib
import json
import os
from pathlib import Path


CHECKPOINT_SHA256 = "01d8b8820ce7d6d8a6c4a0a307bda7adbd8b738f0c746264b509f6e4ed666560"


def predict(weights, images):
    # Isolate this run from optional Ultralytics remote integrations.
    os.environ["YOLO_OFFLINE"] = "true"
    from ultralytics import YOLO

    detector = YOLO(str(weights), task="detect")
    gates = ("AND", "OR", "NOT", "NAND", "NOR", "XOR", "XNOR")
    classes = [f"{gate}_{rotation}" for gate in gates for rotation in (0, 90, 180, 270)]
    if detector.names != dict(enumerate(classes)):
        raise ValueError("Unexpected SketchLogic class mapping.")
    for image in images:
        result, = detector.predict(str(image), device="cpu", conf=0.25, iou=0.5,
                                   agnostic_nms=True, verbose=False)
        detections = []
        for box in result.boxes:
            class_id = int(box.cls.item())
            detections.append({
                "label": gates[class_id // 4],
                "rotation_degrees": (class_id % 4) * 90,
                "confidence": box.conf.item(),
                "box_xyxy": box.xyxy[0].tolist(),
            })
        print(json.dumps({"image": str(image), "detections": detections}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("weights", type=Path)
    parser.add_argument("images", type=Path, nargs="+")
    args = parser.parse_args()
    with args.weights.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != CHECKPOINT_SHA256:
            parser.error("Use the verified checkpoint from extract_sketchlogic_model.py.")
    for image in args.images:
        if not image.is_file():
            parser.error(f"Image does not exist: {image}")
    predict(args.weights, args.images)
