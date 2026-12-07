"""Verify graph export and compiled RC frequency responses against ngspice."""

from copy import deepcopy

import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from xml.etree import ElementTree

from jsonschema import Draft202012Validator
import numpy as np

from export_rc import ROOT, export
from converter import analyze
from circuit2vult.kicad_rc_import import import_kicad_rc
from circuit2vult.spice_rc_import import import_spice_rc
from circuit2vult.vultgen.rc_network import generate_rc_network

SAMPLE_RATE = 48_000
IMPULSE_LENGTH = 4096
MAX_GAIN_ERROR_DB = 0.01
MAX_PHASE_ERROR_DEG = 0.1
MAX_STEP_ERROR = 0.005

RENDER_IMPULSE = """
const fs = require('node:fs');
const vm = require('node:vm');
const kernel = {};
vm.runInNewContext(fs.readFileSync(process.argv[1], 'utf8'), kernel);
const init = kernel.Circuit_filter_sample_init;
const run = init ? kernel.Circuit_filter_sample.bind(kernel, init.call(kernel)) :
    kernel.Circuit_filter_sample.bind(kernel);
const samples = Array.from({length: Number(process.argv[2])}, (_, index) =>
    run(index === 0 ? 1 : 0, 1));
process.stdout.write(JSON.stringify(samples));
"""


def write_text_fixture(path, rows=None):
    stream = (
        b"BT /F1 12 Tf 14 TL 50 700 Td (.netlist) Tj T* "
        b"(C1 in out 22n) Tj T* (R1 out 0 47k) Tj T* (.end) Tj ET\n"
    )
    if rows is not None:
        stream = ("BT /F1 12 Tf 14 TL 50 700 Td " +
                  " T* ".join(f"({row}) Tj" for row in rows) + " ET\n").encode("ascii")
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
        b"/Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        f"<< /Length {len(stream)} >>\nstream\n".encode() + stream + b"endstream",
    ]
    data = bytearray(b"%PDF-1.4\n")
    offsets = []
    for number, obj in enumerate(objects, 1):
        offsets.append(len(data))
        data.extend(f"{number} 0 obj\n".encode() + obj + b"\nendobj\n")
    xref = len(data)
    size = len(objects) + 1
    data.extend(f"xref\n0 {size}\n0000000000 65535 f \n".encode())
    for offset in offsets:
        data.extend(f"{offset:010d} 00000 n \n".encode())
    data.extend(f"trailer\n<< /Size {size} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode())
    path.write_bytes(data)


def simulate(ngspice, deck, work):
    work.mkdir()
    body, end = deck.rstrip().rsplit("\n", 1)
    if end != ".end":
        raise ValueError("Expected .end at the end of the SPICE deck")
    (work / "test.cir").write_text(
        body + "\n.control\nset wr_singlescale\nset numdgt=15\nrun\n"
        "wrdata response.tsv v(out)\nquit\n.endc\n.end\n", encoding="utf-8",
    )
    result = subprocess.run(
        [ngspice, "-b", "-n", "test.cir"], cwd=work, check=True,
        capture_output=True, text=True, timeout=30,
    )
    response = work / "response.tsv"
    if not response.is_file():
        raise ValueError(f"ngspice produced no AC response:\n{result.stdout}\n{result.stderr}")
    rows = np.loadtxt(response, ndmin=2)
    if rows.shape != (37, 3) or not np.isfinite(rows).all():
        raise ValueError(f"Unexpected AC data shape or values: {rows.shape}")
    expected = np.geomspace(20, 20_000, 37)
    np.testing.assert_allclose(rows[:, 0], expected, rtol=1e-7)
    return rows[:, 0], rows[:, 1] + 1j * rows[:, 2]


def compiled_impulse(source_code, work):
    source = work / "Circuit.vult"
    source.write_text(source_code, encoding="utf-8")
    kernel = subprocess.check_output(
        [ROOT / "node_modules/.bin/vultc", "-jscode", source], text=True, timeout=30,
    )
    script = work / "Circuit.js"
    script.write_text(kernel, encoding="utf-8")
    samples = np.asarray(json.loads(subprocess.check_output(
        ["node", "-e", RENDER_IMPULSE, script, str(IMPULSE_LENGTH)], text=True, timeout=30,
    )), dtype=float)
    if samples.shape != (IMPULSE_LENGTH,) or not np.isfinite(samples).all():
        raise ValueError("Compiled Vult returned incomplete or non-finite impulse data")
    if np.max(np.abs(samples[-128:])) > 1e-12:
        raise ValueError("Impulse response did not settle within the measurement window")

    return samples


def frequency_response(samples, frequencies, sample_rate=SAMPLE_RATE):
    # The bilinear transform maps the analog sweep to digital angular frequency.
    omega = 2 * np.arctan(np.pi * frequencies / sample_rate)
    return np.exp(-1j * np.outer(omega, np.arange(IMPULSE_LENGTH))) @ samples


def verify(ngspice, work, kicad_xml=None):
    corpus = ROOT / "tests/corpus/rc"
    schema = json.loads((ROOT / "docs/schema/rc-circuit-v1.json").read_text())
    Draft202012Validator.check_schema(schema)
    validator = Draft202012Validator(schema)
    text_pdf = work / "high_pass.pdf"
    write_text_fixture(text_pdf)
    results = {}
    for kind, pdf in (("low_pass", ROOT / "examples/vector_rc.pdf"), ("high_pass", text_pdf)):
        output = work / kind
        model = export(pdf, output)
        if model["kind"] != kind:
            raise ValueError(f"Expected {kind}, got {model['kind']}")
        actual = json.loads((output / "circuit.json").read_text())
        expected = json.loads((corpus / f"{kind}.json").read_text())
        validator.validate(actual)
        validator.validate(expected)
        verify_graph(kind, actual, expected)

        frequencies, reference = simulate(ngspice, (corpus / f"{kind}.cir").read_text(), output / "reference")
        _, exported = simulate(ngspice, (output / "circuit.cir").read_text(), output / "exported")
        np.testing.assert_allclose(exported, reference, rtol=1e-8, atol=1e-12)
        measured = frequency_response(compiled_impulse(model["source"], output), frequencies)
        results[kind] = response_errors(kind, measured, reference)

    results.update(verify_loaded_cascade(ngspice, corpus, work, kicad_xml))
    deck = (corpus / "loaded_cascade.cir").read_text(encoding="utf-8")
    output = work / "spice_import"
    output.mkdir()
    frequencies, reference = simulate(ngspice, deck, output / "reference")
    source = generate_rc_network(import_spice_rc(deck), SAMPLE_RATE)
    measured = frequency_response(compiled_impulse(source, output), frequencies)
    results["spice_import"] = response_errors("spice_import", measured, reference)
    output = work / "kicad_xml"
    output.mkdir()
    graph = import_kicad_rc((corpus / "loaded_cascade.xml").read_text(encoding="utf-8"))
    verify_graph("kicad_xml", graph, json.loads((corpus / "loaded_cascade.json").read_text()))
    source = generate_rc_network(graph, SAMPLE_RATE)
    measured = frequency_response(compiled_impulse(source, output), frequencies)
    results["kicad_xml"] = response_errors("kicad_xml", measured, reference)
    results.update(verify_sallen_key(ngspice, corpus, work))
    results.update(verify_potentiometer(ngspice, corpus, work))
    return results


def verify_sallen_key(ngspice, corpus, work):
    deck = (corpus / "sallen_key.cir").read_text(encoding="utf-8")
    values = json.loads((corpus / "sallen_key.json").read_text(encoding="utf-8"))
    results = {}
    for name, shunt, reference_deck in (
        ("sallen_key", values["shunt_capacitance"], deck),
        ("sallen_key_c2_changed", 44e-9, deck.replace("sense 0 22n", "sense 0 44n")),
    ):
        output = work / name
        output.mkdir()
        frequencies, reference = simulate(ngspice, reference_deck, output / "reference")
        pdf = output / "schematic.pdf"
        # The references and node names differ from the SPICE testbench.
        write_text_fixture(pdf, [".netlist", "R21 in join 3.3k", "R12 tap join 4.7k",
                                 "C13 out join 47n", f"C23 0 tap {shunt * 1e9:.0f}n",
                                 "O7 out out tap", ".end"])
        model = analyze(pdf)
        follower = model["topology"]["follower"]
        if follower["terminals"] != {"out": "out", "negative": "out", "positive": "tap"}:
            raise ValueError("Incorrect Sallen-Key follower pin mapping")
        source = model["source"]
        expected_parts = {
            "r1": ("R21", {"in", "join"}),
            "r2": ("R12", {"join", "tap"}),
            "feedback_capacitance": ("C13", {"join", "out"}),
            "shunt_capacitance": ("C23", {"tap", "0"}),
        }
        extracted = model["topology"]["passive"]
        if {part["role"]: (part["designator"], set(part["terminals"])) for part in extracted} != expected_parts:
            raise ValueError("Incorrect Sallen-Key passive topology")
        expected_values = values | {"shunt_capacitance": shunt}
        for part in extracted:
            np.testing.assert_allclose(part["value_si"], expected_values[part["role"]], rtol=1e-12, atol=0)
        samples = compiled_impulse(source, output)
        measured = frequency_response(samples, frequencies)
        results[name] = response_errors(name, measured, reference)
        results[name]["max_step_error"] = verify_step(ngspice, reference_deck, samples, output)
    return results


def verify_graph(name, actual, expected):
    def sorted_parts(graph):
        return sorted(graph["components"], key=lambda part: part["designator"])

    for part, reference in zip(sorted_parts(actual), sorted_parts(expected), strict=True):
        np.testing.assert_allclose(part["value_si"], reference["value_si"], rtol=1e-12, atol=0)
        if {k: v for k, v in part.items() if k != "value_si"} != {
            k: v for k, v in reference.items() if k != "value_si"
        }:
            raise ValueError(f"{name}: topology differs for {reference['designator']}")
    if actual["ports"] != expected["ports"] or actual["schema_version"] != expected["schema_version"]:
        raise ValueError(f"{name}: exported graph metadata differs from the independent graph")


def response_errors(name, measured, reference):
    ratio = measured / reference
    gain_error = float(np.max(np.abs(20 * np.log10(np.abs(ratio)))))
    phase_error = float(np.max(np.abs(np.angle(ratio, deg=True))))
    if not 0 <= gain_error <= MAX_GAIN_ERROR_DB or not 0 <= phase_error <= MAX_PHASE_ERROR_DEG:
        raise ValueError(f"{name}: AC error {gain_error:g} dB and {phase_error:g} degrees")
    return {
        "frequency_points": len(reference),
        "max_gain_error_db": gain_error,
        "max_phase_error_deg": phase_error,
    }


def numbered_pins(xml):
    return {
        f"{node.get('ref')}.{node.get('pin')}": net.get("name")
        for net in ElementTree.fromstring(xml).findall("nets/net")
        for node in net.findall("node")
    }


def verify_loaded_cascade(ngspice, corpus, work, kicad_xml=None):
    output = work / "loaded_cascade"
    pdf = corpus / "loaded_cascade.pdf"
    export(pdf, output)
    provenance = json.loads((output / "provenance.json").read_text())
    source = (output / "Circuit.vult").read_bytes()
    assert provenance["pdf_sha256"] == sha256(pdf.read_bytes()).hexdigest()
    assert provenance["vult_sha256"] == sha256(source).hexdigest()
    assert provenance["solver_coverage"]["source_sha256"] == provenance["vult_sha256"]
    base = json.loads((output / "circuit.json").read_text(encoding="utf-8"))
    expected = json.loads((corpus / "loaded_cascade.json").read_text(encoding="utf-8"))
    verify_graph("loaded_cascade", base, expected)
    committed_xml = (corpus / "loaded_cascade.xml").read_text(encoding="utf-8")
    reference_xml = kicad_xml if kicad_xml is not None else committed_xml
    reference_graph = import_kicad_rc(reference_xml)
    verify_graph("loaded_cascade PDF vs KiCad", base, reference_graph)
    pin_map = numbered_pins(reference_xml)
    if pin_map != numbered_pins(committed_xml):
        raise ValueError("Fresh KiCad pin assignments differ from the versioned export")
    deck = (corpus / "loaded_cascade.cir").read_text(encoding="utf-8")
    cases = {
        "loaded_cascade": (base, deck),
        "cascade_higher_source_impedance": (
            changed_component_value(base, "R1", 3300),
            deck.replace("Rsource in mid 1k", "Rsource in mid 3.3k"),
        ),
        "cascade_heavier_load": (
            changed_component_value(base, "R3", 2200),
            deck.replace("Rload out 0 10k", "Rload out 0 2.2k"),
        ),
    }
    results = {}
    for name, (graph, reference_deck) in cases.items():
        output = work / name
        output.mkdir(exist_ok=True)
        frequencies, reference = simulate(ngspice, reference_deck, output / "reference")
        if name == "loaded_cascade":
            _, exported = simulate(ngspice, (output / "circuit.cir").read_text(), output / "exported")
            np.testing.assert_allclose(exported, reference, rtol=1e-8, atol=1e-12)
            vult = source.decode("utf-8")
        else:
            vult = generate_rc_network(graph, SAMPLE_RATE)
        samples = compiled_impulse(vult, output)
        measured = frequency_response(samples, frequencies)
        results[name] = response_errors(name, measured, reference)
        results[name]["max_step_error"] = verify_step(ngspice, reference_deck, samples, output)
        results[name]["gain_at_20_hz_db"] = float(20 * np.log10(abs(measured[0])))

    # Same-length replacement preserves the fixture's PDF cross-reference offsets.
    original_pdf = pdf.read_bytes()
    if original_pdf.count(b"(100n)") != 1:
        raise ValueError("Expected exactly one C1 value in the cascade PDF")
    changed_pdf = work / "cascade_c1_changed.pdf"
    changed_pdf.write_bytes(original_pdf.replace(b"(100n)", b"(200n)"))
    output = work / "cascade_c1_changed"
    changed = export(changed_pdf, output)
    expected = changed_component_value(base, "C1", 200e-9)
    verify_graph("cascade_c1_changed", changed["circuit"], expected)
    original_code = [line.partition("//")[0].strip() for line in source.decode().splitlines()]
    changed_code = [line.partition("//")[0].strip() for line in changed["source"].splitlines()]
    if list(filter(None, original_code)) == list(filter(None, changed_code)):
        raise ValueError("C1 PDF mutation did not change executable Vult")
    changed_deck = deck.replace("Cfirst mid 0 100n", "Cfirst mid 0 200n")
    frequencies, reference = simulate(ngspice, changed_deck, output / "reference")
    measured = frequency_response(compiled_impulse(changed["source"], output), frequencies)
    results["cascade_c1_changed"] = response_errors("cascade_c1_changed", measured, reference)
    frequency_index = int(np.argmin(abs(frequencies - 1000)))
    baseline_f, baseline_ref = simulate(ngspice, deck, output / "baseline")
    np.testing.assert_allclose(frequencies, baseline_f)
    gain_delta = float(20 * np.log10(abs(measured[frequency_index] / baseline_ref[frequency_index])))
    if gain_delta >= -1:
        raise ValueError("Doubling C1 must increase attenuation near 1 kHz by at least 1 dB")
    results["cascade_c1_changed"]["gain_delta_near_1khz_db"] = gain_delta

    designators = {part["designator"] for part in base["components"]}
    results["loaded_cascade"]["topology"] = {
        "pdf_sha256": provenance["pdf_sha256"],
        "schematic_sha256": sha256((corpus / "loaded_cascade.kicad_sch").read_bytes()).hexdigest(),
        "reference": "fresh_kicad_export" if kicad_xml is not None else "versioned_kicad_export",
        "kicad_pin_to_net": pin_map,
        "pdf_terminal_identity": "unordered_passive_pairs",
        "matched_components": len(designators),
        "solver_operations": provenance["solver_coverage"]["components"],
    }
    assert set(provenance["component_locations"]) == designators
    assert set(provenance["solver_coverage"]["components"]) == designators

    frequencies, reference = simulate(ngspice, deck, work / "loaded_cascade_rate_reference")
    for rate in (44_100, 96_000):
        name = f"loaded_cascade_{rate}"
        output = work / name
        output.mkdir()
        samples = compiled_impulse(generate_rc_network(base, rate), output)
        measured = frequency_response(samples, frequencies, rate)
        results[name] = response_errors(name, measured, reference)
        results[name]["sample_rate_hz"] = rate
        results[name]["max_step_error"] = verify_step(ngspice, deck, samples, output, rate)

    baseline = results["loaded_cascade"]["gain_at_20_hz_db"]
    for name in ("cascade_higher_source_impedance", "cascade_heavier_load"):
        if results[name]["gain_at_20_hz_db"] >= baseline - 0.5:
            raise ValueError(f"{name}: expected at least 0.5 dB more attenuation at 20 Hz")
    return results


def verify_potentiometer(ngspice, corpus, work):
    graph = json.loads((corpus / "potentiometer.json").read_text(encoding="utf-8"))
    reference_deck = (corpus / "potentiometer.cir").read_text(encoding="utf-8")
    results = {}
    for percent, deck in (
        (25, reference_deck),
        (75, reference_deck.replace("out 0 2.5k", "out 0 7.5k").replace("in out 7.5k", "in out 2.5k")),
    ):
        name = f"potentiometer_{percent}"
        output = work / name
        output.mkdir()
        graph["components"][0]["position"] = percent / 100
        frequencies, reference = simulate(ngspice, deck, output / "reference")
        source = generate_rc_network(graph, SAMPLE_RATE)
        samples = compiled_impulse(source, output)
        measured = frequency_response(samples, frequencies)
        results[name] = response_errors(name, measured, reference)
        results[name]["gain_at_20_hz_db"] = float(20 * np.log10(abs(measured[0])))

    for percent, deck in (
        (0, reference_deck.replace("Rbottom out 0 2.5k", "Vprobe out 0 0")
            .replace("Rtop in out 7.5k", "Rtop in out 10k")),
        (100, reference_deck.replace("Rbottom out 0 2.5k", "Rbottom out 0 10k")
            .replace("Rtop in out 7.5k", "Vprobe out in 0")),
    ):
        name = f"potentiometer_{percent}"
        output = work / name
        output.mkdir()
        graph["components"][0]["position"] = percent / 100
        frequencies, reference = simulate(ngspice, deck, output / "reference")
        source = generate_rc_network(graph, SAMPLE_RATE)
        measured = frequency_response(compiled_impulse(source, output), frequencies)
        error = float(np.max(np.abs(measured - reference)))
        if not 0 <= error <= 1e-12:
            raise ValueError(f"{name}: exact end-stop response differs by {error:g}")
        results[name] = {"frequency_points": len(reference), "max_absolute_gain_error": error}

    if results["potentiometer_75"]["gain_at_20_hz_db"] <= results["potentiometer_25"]["gain_at_20_hz_db"] + 6:
        raise ValueError("Potentiometer rotation did not produce the expected gain change")
    return results


def verify_step(ngspice, deck, impulse, output, sample_rate=SAMPLE_RATE):
    step_deck = deck.replace("Vin in 0 DC 0 AC 1", "Vin in 0 PULSE(0 1 100u 1n 1n 6m 12m)")
    step_deck = step_deck.replace(
        ".ac dec 12 20 20000",
        ".control\nset wr_singlescale\nset numdgt=15\ntran 0.5u 5m 0 0.5u\n"
        "wrdata step.tsv v(out)\nquit\n.endc",
    )
    (output / "step.cir").write_text(step_deck, encoding="utf-8")
    subprocess.run(
        [ngspice, "-b", "-n", "step.cir"], cwd=output, check=True,
        capture_output=True, text=True, timeout=30,
    )
    time, voltage = np.loadtxt(output / "step.tsv", unpack=True)
    # A discrete sample represents the midpoint of its hold interval.
    sample_times = 100e-6 + (np.arange(round(0.004 * sample_rate)) + 0.5) / sample_rate
    if not np.isfinite(voltage).all() or not np.all(np.diff(time) > 0) or time[-1] < sample_times[-1]:
        raise ValueError("Incomplete or invalid ngspice step response")
    reference = np.interp(sample_times, time, voltage)
    error = float(np.max(np.abs(np.cumsum(impulse[:len(sample_times)]) - reference)))
    if not 0 <= error <= MAX_STEP_ERROR:
        raise ValueError(f"Step response differs by {error:g} for a 1 V input")
    return error


def changed_component_value(graph, designator, value):
    changed = deepcopy(graph)
    part = next(part for part in changed["components"] if part["designator"] == designator)
    part["value_si"] = value
    return changed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ngspice", default="ngspice", help="ngspice executable")
    parser.add_argument("--report", type=Path, help="Write the comparison results as JSON")
    parser.add_argument("--kicad-netlist", type=Path, help="Check a fresh XML export of the cascade")
    args = parser.parse_args()
    kicad_xml = args.kicad_netlist.read_text(encoding="utf-8") if args.kicad_netlist else None
    with TemporaryDirectory() as directory:
        results = verify(args.ngspice, Path(directory), kicad_xml)
    report = json.dumps({
        "sample_rate_hz": SAMPLE_RATE,
        "analog_sweep_hz": [20, 20_000],
        "limits": {"gain_db": MAX_GAIN_ERROR_DB, "phase_deg": MAX_PHASE_ERROR_DEG, "step_v": MAX_STEP_ERROR},
        "circuits": results,
    }, indent=2, allow_nan=False) + "\n"
    if args.report:
        args.report.write_text(report, encoding="utf-8")
    print(report, end="")


if __name__ == "__main__":
    main()
