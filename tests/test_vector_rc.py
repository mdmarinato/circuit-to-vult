from pathlib import Path
import tempfile
import unittest

from converter import ROOT, analyze


class VectorCircuitTests(unittest.TestCase):
    fixture = ROOT / "examples/vector_rc.pdf"

    def modified(self, old, new):
        # Same-length edits preserve the cross-reference offsets in the fixture.
        data = self.fixture.read_bytes()
        self.assertEqual(data.count(old), 1)
        self.assertEqual(len(old), len(new))
        with tempfile.TemporaryDirectory() as directory:
            pdf = Path(directory) / "cell.pdf"
            pdf.write_bytes(data.replace(old, new))
            return analyze(pdf)

    def test_capacitance_changes_transfer_function(self):
        original = analyze(self.fixture)
        changed = self.modified(b"<3130306e>", b"<3230306e>")  # 100n -> 200n
        self.assertEqual(original["kind"], "low_pass")
        self.assertIn("159 Hz", original["evidence"][-1])
        self.assertIn("79.6 Hz", changed["evidence"][-1])
        self.assertNotEqual(original["source"], changed["source"])

    def test_gap_is_not_connected(self):
        with self.assertRaisesRegex(ValueError, "capacitor plates"):
            self.modified(b"190 98 l", b"190 99 l")


class VectorNetworkTests(VectorCircuitTests):
    fixture = ROOT / "tests/corpus/rc/loaded_cascade.pdf"

    def test_capacitance_changes_transfer_function(self):
        original = analyze(self.fixture)
        changed = self.modified(b"(100n)", b"(200n)")
        self.assertEqual(original["kind"], "rc_network")
        component = next(part for part in changed["circuit"]["components"] if part["designator"] == "C1")
        self.assertAlmostEqual(component["value_si"], 200e-9, places=15)
        self.assertNotEqual(original["source"], changed["source"])
        self.assertEqual(original["component_locations"]["C1"]["page"], 1)

    def test_gap_is_not_connected(self):
        with self.assertRaisesRegex(ValueError, "unresolved wire or terminal"):
            self.modified(b"170 300 m 170 245 l", b"170 298 m 170 245 l")

    def test_dot_connects_crossing_wire_to_output(self):
        from types import SimpleNamespace

        import pdfplumber

        from vector_rc import read_vector_rc

        with pdfplumber.open(self.fixture) as pdf:
            page = pdf.pages[0]
            # Extend the load lead through the output wire with both ends beyond
            # the intersection. This leaves R3 floating until the dot is added.
            lines = [
                {**line, "top": 80}
                if line["x0"] == line["x1"] == 400 and line["top"] == 100 else line
                for line in page.lines
            ]
            drawing = SimpleNamespace(
                lines=lines, curves=page.curves, rects=page.rects,
                images=page.images, extract_words=page.extract_words,
            )
            with self.assertRaisesRegex(ValueError, "unresolved wire or terminal"):
                read_vector_rc(drawing)

            drawing.rects = [
                *page.rects,
                {"fill": True, "x0": 398.5, "x1": 401.5, "top": 98.5, "bottom": 101.5},
            ]
            self.assertEqual(read_vector_rc(drawing), read_vector_rc(page))
