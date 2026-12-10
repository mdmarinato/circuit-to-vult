"""Measure recognition on separate RC layouts with annotated anchors and known netlists."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import os
import subprocess
import sys
from tempfile import TemporaryDirectory

import pdfplumber

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tests")]
from converter import analyze_netlist
from scripts.check_degraded_scans import measure, prepare_scan
from test_vector_topology import vector_fixture

CASES = (
    ("kicad-rotated-labels", 220, 22, {}, False),
    ("straight-alternate", 220, 22, {}, False),
    ("ground-detour", 100, 33, {"routed_wire": "bent"}, False),
    ("sideways-capacitor", 150, 15, {"sideways_capacitor": True}, False),
    ("open-ground", 220, 22, {}, True),
    ("crossing-conflict", 100, 33, {"crossing": True, "dot": True}, True),
)
DPI = (144, 96, 72)


def summarize(cases):
    positives = [case for case in cases if not case["negative_control"]]
    negatives = [case for case in cases if case["negative_control"]]
    return {
        "positive_cases": len(positives),
        "correct_exports": sum(case["correct_export"] for case in positives),
        "negative_cases": len(negatives),
        "negative_controls_blocked": sum(case["negative_control_blocked"] for case in negatives),
        "false_acceptances": sum(case["false_acceptance"] for case in cases),
        "reviewed_correct_exports": sum(case["reviewed_correct_export"] for case in cases),
        "reviewed_negative_controls_blocked": sum(
            case["reviewed_negative_control_blocked"] for case in negatives),
        "reviewed_false_acceptances": sum(case["reviewed_false_acceptance"] for case in cases),
        "positive_fields": {
            outcome: sum(case["field_results"][outcome] for case in positives)
            for outcome in ("correct", "incorrect", "unresolved")
        },
    }


def run(directory):
    results = []
    for name, capacitance, resistance, options, blocked in CASES:
        values = {"C1": f"{capacitance}n", "R1": f"{resistance}k"}
        if name == "kicad-rotated-labels":
            provenance = "fixtures/kicad/rc_rotated_fields.pdf"
            vector = (ROOT / provenance).read_bytes()
            selection = {"symbol_region": [640, 430, 920, 620],
                         "net_anchors": {"in": [691, 490], "out": [878, 490], "0": [821, 590]}}
        else:
            provenance = "tests/test_vector_topology.py::vector_fixture"
            scale = 0.45
            vector = vector_fixture(scale=scale, **options)
            vector = vector.replace(b"(10k)", f"({values['R1']})".encode())
            vector = vector.replace(b"(100n)", f"({values['C1']})".encode())
            if name == "open-ground":
                vector = vector.replace(b"190 91 m 190 52 l", b"190 81 m 190 52 l")
            ground_x = 239 if options.get("sideways_capacitor") else 190
            # Sample the ground wire just above its endpoint at every DPI, including the controls.
            selection = {"symbol_region": [round(point * scale) for point in (100, 71, 488, 265)],
                         "net_anchors": {key: [round(point * scale) for point in pair] for key, pair in
                                         {"in": [100, 142], "out": [468, 142],
                                          "0": [ground_x * 2, 312]}.items()}}
        with pdfplumber.open(BytesIO(vector)) as document:
            image = document.pages[0].to_image(resolution=144, antialias=True).original.convert("L")
        pins = {"R1": ["in", "out"], "C1": ["out", None if name == "open-ground" else "0"]}
        expected = (None if blocked else analyze_netlist(
            f".netlist\nR1 in out {values['R1']}\nC1 out 0 {values['C1']}\n.end\n".encode())["source"])
        for dpi in DPI:
            scan = directory / f"{name}-{dpi}.pdf"
            annotation = prepare_scan(scan, image, selection, dpi, 1, 0)
            try:
                measured = measure(scan, annotation, pins, expected, values, verify_reviewed=True)
            except ValueError as error:
                measured = {"status": "rejected", "reason": str(error),
                            "field_results": {"correct": 0, "incorrect": 0, "unresolved": 4}}
            exported = "vult_matches" in measured
            exact = all(measured.get(key) is True for key in ("values_match", "pins_match", "vult_matches"))
            reviewed_exported = measured.get("reviewed_accepted", False)
            reviewed_exact = measured.get("reviewed_correct_export", False)
            results.append({
                "case": name, "dpi": dpi, "negative_control": blocked,
                "source": provenance,
                "source_sha256": sha256(vector).hexdigest(),
                "raster_pdf_sha256": annotation["pdf_sha256"],
                "expected_values": values, "expected_pins": pins,
                "selection": selection,
                "accepted": exported, "correct_export": not blocked and exact,
                "false_acceptance": exported and (blocked or not exact),
                "negative_control_blocked": (not exported) if blocked else None,
                "reviewed_false_acceptance": reviewed_exported and (blocked or not reviewed_exact),
                "reviewed_negative_control_blocked": (not reviewed_exported) if blocked else None,
                **measured,
            })
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT / "build/independent-scans.json")
    args = parser.parse_args()
    with TemporaryDirectory() as temporary:
        cases = run(Path(temporary))
    report = {
        "scope": "KiCad and authored vector RC layouts with operator-provided anchors, rasterized in the lab.",
        "cases": cases,
        "summary": summarize(cases),
        "by_dpi": {dpi: summarize([case for case in cases if case["dpi"] == dpi]) for dpi in DPI},
        "rapidocr_enabled": os.environ.get("CIRCUIT_RAPIDOCR") == "1",
        "tesseract": subprocess.check_output(["tesseract", "--version"], text=True).splitlines()[0],
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2)+"\n")
    print(json.dumps(report["summary"]))
    raise SystemExit(int(bool(report["summary"]["false_acceptances"]
                              or report["summary"]["reviewed_false_acceptances"])))
