from hashlib import sha256
import json
import unittest

import pdfplumber

from circuit2vult.vector_connectivity import Point, crop_wiring, trace_terminals
from converter import ROOT


class MonotronCropTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        fixture = ROOT / "tests/corpus/monotron/r71_c21.json"
        cls.expected = json.loads(fixture.read_text())
        pdf = ROOT / "examples/monotron_DELAY_sch.pdf"
        if sha256(pdf.read_bytes()).hexdigest() != cls.expected["sha256"]:
            raise ValueError("The Monotron annotation belongs to a different PDF revision")
        with pdfplumber.open(pdf) as book:
            page = book.pages[cls.expected["page"] - 1]
            cls.wires, cls.dots = crop_wiring(page, cls.expected["bbox"])
            cls.labels = set(page.crop(cls.expected["bbox"]).extract_text().split())
        cls.terminals = {name: Point(*coords) for name, coords in cls.expected["terminals"].items()}

    def test_local_graph_matches_manual_annotation(self):
        self.assertEqual(len(self.dots), 2)
        self.assertEqual(trace_terminals(self.wires, self.dots, self.terminals), (self.expected["nets"], []))

    def test_crop_contains_annotated_designators_and_values(self):
        for designator, value in self.expected["values"].items():
            with self.subTest(designator=designator):
                self.assertIn(designator, self.labels)
                self.assertIn(value, self.labels)

    def test_open_wire_splits_the_rc_series_node(self):
        # Remove the middle segment while leaving the stubs at both pins.
        opened = [
            (a, b) for a, b in self.wires
            if not (188 < a.y < 190 and 642 < min(a.x, b.x) < 643 and 649 < max(a.x, b.x) < 650)
        ]
        self.assertEqual(len(opened), len(self.wires) - 1)
        self.assertEqual(
            trace_terminals(opened, self.dots, self.terminals),
            ([["C21.left"], ["C21.right", "R73.right"], ["R71.left", "R73.left"], ["R71.right"]], []),
        )

    def test_crossing_only_shorts_when_a_dot_is_added(self):
        # A separate vertical trace crosses the R71–C21 wire away from its ends.
        crossing = (Point(645, 184), Point(645, 194))
        wires = [*self.wires, crossing]
        terminals = {**self.terminals, "probe": crossing[0]}
        self.assertEqual(trace_terminals(wires, self.dots, terminals), ([*self.expected["nets"], ["probe"]], []))
        shorted = [*self.dots, Point(645, 188.819)]
        self.assertEqual(
            trace_terminals(wires, shorted, terminals),
            ([["C21.left", "R71.right", "probe"], *self.expected["nets"][1:]], []),
        )
