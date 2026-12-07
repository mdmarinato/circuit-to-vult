"""Check the PDF wires against terminal positions verified by the KiCad XML export."""

from unittest import TestCase

import pdfplumber

from converter import ROOT


class KiCadFixtureTests(TestCase):
    def test_exported_wires_meet_the_four_reference_pins(self):
        # Each path runs from a verified terminal to its label or common junction.
        nets = {
            "R1.1 /IN": ((345.6, 244.8), (363.6, 244.8)),
            "R1.2 /OUT": ((385.2, 244.8), (410.4, 244.8)),
            "C1.1 /OUT": ((410.4, 244.8), (410.4, 255.6)),
            "C1.2 /GND": ((410.4, 277.2), (410.4, 295.2)),
        }
        with pdfplumber.open(ROOT / "fixtures/kicad/rc.pdf") as document:
            page = document.pages[0]
            wires = {
                ((round(line["x0"], 2), round(line["top"], 2)),
                 (round(line["x1"], 2), round(line["bottom"], 2)))
                for line in page.lines if line["stroking_color"] == (0.0, 0.588235, 0.0)
            }
            self.assertTrue({"IN", "OUT", "GND"} <= set(page.extract_text().split()))
            for pin, wire in nets.items():
                with self.subTest(pin=pin):
                    self.assertIn(wire, wires)
