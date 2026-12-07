"""Render annotated circuit fixtures for optional raster recognition experiments."""
import argparse
from io import BytesIO
import json
from pathlib import Path
import sys

import pdfplumber
from PIL import ImageFilter

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tests")]
from test_vector_topology import vector_fixture


def render(output, dpi):
    low = {"R1.1": "IN", "R1.2": "OUT", "C1.1": "OUT", "C1.2": "GND"}
    high = {"C1.1": "IN", "C1.2": "OUT", "R1.1": "OUT", "R1.2": "GND"}
    # Manually checked body bounds in PDF points, including outlines and plates.
    # Leads and text are excluded from component boxes.
    low_boxes = {"R1": (366.8, 241.8, 382, 247.8), "C1": (404.3, 263.8, 416.5, 269)}
    high_boxes = {"C1": (371.8, 238.7, 377, 250.9), "R1": (407.4, 258.8, 413.4, 274)}
    boxes_by_case = {"low-pass": low_boxes, "high-pass": high_boxes, "open-pin": high_boxes,
                     "short-lead": high_boxes, "rotated-fields": low_boxes,
                     "crossing": {"R1": (84, 64, 126, 78), "C1": (179, 111, 201, 120)},
                     "junction": {"R1": (84, 64, 126, 78), "C1": (179, 111, 201, 120)}}
    cases = [
        ("low-pass", "rc_mono_no_popups.pdf", low, None),
        ("high-pass", "high_pass_mono_no_popups.pdf", high, None),
        ("open-pin", "high_pass_open_mono_no_popups.pdf", {**high, "R1.2": None}, None),
        ("crossing", None, low, False),
        ("junction", None, None, True),
        ("rotated-fields", "rc_rotated_fields.pdf", low, None),
        ("short-lead", "high_pass_short.pdf", high, None),
    ]
    output.mkdir(parents=True, exist_ok=True)
    manifest = []
    for name, fixture, pins, junction in cases:
        if fixture:
            source = ROOT / "fixtures/kicad" / fixture
            pdf = source
            bounds = (320, 215, 470, 315)
            provenance = str(source.relative_to(ROOT))
        else:
            pdf = BytesIO(vector_fixture(crossing=True, dot=junction))
            bounds = None
            provenance = "tests/test_vector_topology.py::vector_fixture"
        with pdfplumber.open(pdf) as document:
            page = document.pages[0]
            if bounds:
                page = page.crop(bounds)
            image = page.to_image(resolution=dpi, antialias=True).original.convert("L")
            filename = f"{name}.png"
            image.save(output / filename)
            manifest.append({
                "image": filename, "source": provenance, "dpi": dpi,
                "size": list(image.size), "crop_pdf_points": bounds,
                "expected_values_si": ({"R1": 22000, "C1": 220e-9} if name == "rotated-fields"
                                       else {"R1": 10000, "C1": 100e-9}),
                "expected_pin_nets": pins,
                "crossing_joins": junction,
                "exportable": pins is not None and None not in pins.values(),
            })
            if name in boxes_by_case:
                x0, y0 = bounds[:2] if bounds else (0, 0)
                manifest[-1]["symbol_boxes_xyxy"] = {
                    ref: [round((point - origin) * dpi / 72, 3)
                          for point, origin in zip(box, (x0, y0, x0, y0))]
                    for ref, box in boxes_by_case[name].items()
                }
            if name == "open-pin":
                # Probe the known gap in a narrow strip around the resistor lead.
                # A filled row is only pixel evidence, not a circuit graph.
                scale = dpi / 72
                x0, y0 = bounds[:2]
                box = (int((408 - x0) * scale), int((275 - y0) * scale),
                       int((413 - x0) * scale) + 1, int((284 - y0) * scale) + 1)
                binary = image.point(lambda value: 255 if value < 190 else 0)
                closed = binary.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.MinFilter(5))
                gaps = {}
                for key, mask in (("original", binary), ("after_closing", closed)):
                    strip = mask.crop(box)
                    gaps[key] = sum(strip.crop((0, row, strip.width, row + 1)).getbbox() is None
                                    for row in range(strip.height))
                manifest[-1]["open_pin_blank_rows"] = gaps
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--dpi", type=int, choices=(72, 144, 300), default=144)
    args = parser.parse_args()
    render(args.output, args.dpi)
