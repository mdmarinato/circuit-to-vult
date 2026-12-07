import unittest

from scripts.audit_pdf_labels import nearby_words


class NearbyWordsTests(unittest.TestCase):
    def test_ranks_by_box_distance_and_keeps_competing_words(self):
        anchor = [0, 0, 5, 5]
        words = [
            ("R1", anchor, None),
            ("10k", [8, 0, 12, 5], 90),
            ("R2", [0, 6, 5, 8], 95),
            ("distant", [20, 20, 25, 25], 95),
        ]
        ranked = nearby_words(anchor, words, radius=6)
        self.assertEqual([item["text"] for item in ranked], ["R2", "10k"])
        self.assertEqual([item["distance_pt"] for item in ranked], [1, 3])
