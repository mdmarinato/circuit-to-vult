import unittest

from converter import ROOT, analyze
from rc_netlist import parse_rc


class RCNetlistTests(unittest.TestCase):
    def test_text_and_vector_match_known_connectivity(self):
        vector = analyze(ROOT / "examples/vector_rc.pdf")["circuit"]
        text = parse_rc("C1 0 OUT 100n\nR1 OUT IN 10k").graph()
        self.assertEqual(vector, text)
        self.assertEqual(vector["ports"], {"input": "in", "output": "out", "ground": "0"})
        resistor, capacitor = vector["components"]
        self.assertEqual(resistor["terminals"], ["in", "out"])
        self.assertEqual(resistor["value_si"], 10_000)
        self.assertEqual(capacitor["terminals"], ["0", "out"])
        self.assertAlmostEqual(capacitor["value_si"], 100e-9, places=15)

    def test_variable_high_pass(self):
        circuit = parse_rc("C1 in out 10n\nVR2 out 0 100k")
        self.assertEqual(circuit.kind, "high_pass")
        self.assertTrue(circuit.resistor.adjustable)
        self.assertEqual(circuit.resistor.designator, "VR2")

    def test_unsupported_connections_are_rejected(self):
        for rows in ("R1 in out 10k\nC1 out gnd 100n", "R1 in out 10k\nC1 out out 100n"):
            with self.subTest(rows=rows), self.assertRaisesRegex(ValueError, "Unsupported topology"):
                parse_rc(rows)

    def test_duplicate_parts_and_nonpositive_values_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "one resistor and one capacitor"):
            parse_rc("R1 in out 10k\nVR2 in out 20k\nC1 out 0 100n")
        with self.assertRaisesRegex(ValueError, "finite and positive"):
            parse_rc("R1 in out 0\nC1 out 0 100n")
