"""Synthetic PDF fixtures for the RC reader's supported wiring conventions."""

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from converter import analyze


def vector_fixture(rotation=0, scale=1, crossing=False, split=False, dot=False, tee=False,
                   ground_symbol=False, ground_gap=0, ground_label=False, ground_on_output=False):
    wires = [
        "45 139 m 85 139 l", "125 139 m 190 139 l", "190 139 m 237 139 l",
        "190 139 m 190 98 l", "180 98 m 200 98 l", "180 91 m 200 91 l",
        "190 91 m 190 52 l",
    ]
    if crossing:
        wires.append("237 139 m 270 139 l" if not split else "237 139 m 255 139 l")
        wires.append("190 52 m 255 52 l")
        wires.append("255 52 m 255 151 l" if not split else "255 52 m 255 139 l")
        if split:
            wires.extend(("255 139 m 270 139 l", "255 139 m 255 151 l"))
    if tee:
        wires.append("237 139 m 262 139 l")
        wires.append("247 139 m 247 113 l")
    labels = [(35, 144, "IN"), (229, 144, "OUT"), (180, 38, "GND"),
              (90, 160, "R1"), (106, 160, "10k"), (202, 95, "C1"), (220, 95, "100n")]
    if ground_symbol:
        if not ground_label:
            labels = [label for label in labels if label[2] != "GND"]
        x, y = (237, 113) if ground_on_output else (190, 52)
        if ground_on_output:
            wires.append("237 139 m 237 113 l")
        else:
            wires[6] = f"190 91 m 190 {y + ground_gap} l"
        wires.extend(f"{x - half} {y - offset} m {x + half} {y - offset} l"
                     for half, offset in ((9, 0), (6, 4), (3, 8)))
    commands = [f"{scale} 0 0 {scale} 0 0 cm", "85 133 40 12 re S"]
    commands.extend(f"{wire} S" for wire in wires)
    if dot:
        commands.append(
            "257 139 m 257 140.105 256.105 141 255 141 c "
            "253.895 141 253 140.105 253 139 c 253 137.895 253.895 137 255 137 c "
            "256.105 137 257 137.895 257 139 c h f"
        )
    commands.extend(f"BT /F1 8 Tf 1 0 0 1 {x} {y} Tm ({label}) Tj ET"
                    for x, y, label in labels)
    stream = "\n".join(commands) + "\n"
    objects = [
        "<< /Type /Catalog /Pages 2 0 R >>",
        "<< /Type /Pages /Count 1 /Kids [3 0 R] >>",
        f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {300 * scale} {210 * scale}] "
        f"/Rotate {rotation} /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
        "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        f"<< /Length {len(stream)} >>\nstream\n{stream}endstream",
    ]
    pdf = "%PDF-1.4\n"
    offsets = []
    for number, body in enumerate(objects, 1):
        offsets.append(len(pdf))
        pdf += f"{number} 0 obj\n{body}\nendobj\n"
    xref = len(pdf)
    pdf += "xref\n0 6\n0000000000 65535 f \n"
    pdf += "".join(f"{offset:010} 00000 n \n" for offset in offsets)
    pdf += f"trailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n"
    return pdf.encode("ascii")


class VectorTopologyTests(TestCase):
    def analyze_fixture(self, **options):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "fixture.pdf"
            path.write_bytes(vector_fixture(**options))
            return analyze(path)

    def assert_same_circuit(self, result):
        baseline = self.analyze_fixture()
        self.assertEqual(result["source"], baseline["source"])
        self.assertEqual(
            {part["id"]: (part["value"], {pin["node"] for pin in part["pins"]})
             for part in result["graph"]["components"]},
            {"r1": (10000, {"in", "out"}), "c1": (100 * 1e-9, {"out", "0"})},
        )

    def test_quarter_turn_rotations_keep_topology_and_coefficients(self):
        for rotation in (90, 180, 270):
            with self.subTest(rotation=rotation):
                self.assert_same_circuit(self.analyze_fixture(rotation=rotation))

    def test_uniform_rescaling_keeps_topology_and_coefficients(self):
        for scale in (0.45, 2.5):
            with self.subTest(scale=scale):
                self.assert_same_circuit(self.analyze_fixture(scale=scale))

    def test_tee_connects_to_the_middle_of_a_wire(self):
        self.assert_same_circuit(self.analyze_fixture(tee=True))

    def test_crossing_without_dot_keeps_nets_separate(self):
        for split in (False, True):
            with self.subTest(split=split):
                self.assert_same_circuit(self.analyze_fixture(crossing=True, split=split))

    def test_dot_joins_crossing_nets_and_conflict_blocks_export(self):
        for split in (False, True):
            with self.subTest(split=split):
                with self.assertRaisesRegex(ValueError, "conflicting net labels"):
                    self.analyze_fixture(crossing=True, split=split, dot=True)


    def test_ground_symbol_keeps_graph_and_coefficients_without_text(self):
        for rotation, scale in ((0, 1), (90, 0.45), (180, 1), (270, 2.5)):
            with self.subTest(rotation=rotation, scale=scale):
                self.assert_same_circuit(self.analyze_fixture(ground_symbol=True,
                                                             rotation=rotation, scale=scale))

    def test_symbol_and_ground_label_can_agree(self):
        self.assert_same_circuit(self.analyze_fixture(ground_symbol=True, ground_label=True))

    def test_nearby_disconnected_symbol_cannot_ground_the_capacitor(self):
        with self.assertRaisesRegex(ValueError, "ground symbol has no connected lead"):
            self.analyze_fixture(ground_symbol=True, ground_gap=0.25)

    def test_ground_symbol_on_output_is_a_conflict(self):
        with self.assertRaisesRegex(ValueError, "conflicting net labels"):
            self.analyze_fixture(ground_symbol=True, ground_on_output=True)
