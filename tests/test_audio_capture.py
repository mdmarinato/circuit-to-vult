"""Check the local coherent spectrum without optional native tools."""

import math
import unittest

import numpy as np

from scripts.check_audio_capture import measure


class AudioCaptureTests(unittest.TestCase):
    def test_tone_harmonic_and_nonharmonic_spur(self):
        rate = 48000
        time = np.arange(rate) / rate
        samples = (0.5 * np.cos(2 * np.pi * 1000 * time)
                   + 0.005 * np.cos(2 * np.pi * 2000 * time)
                   + 0.0005 * np.cos(2 * np.pi * 7300 * time))
        result = measure(samples, rate, 1000)
        self.assertAlmostEqual(result["tone_dbfs"], 20 * math.log10(0.5))
        self.assertAlmostEqual(result["thd_dbc"], -40)
        self.assertAlmostEqual(result["snr_db"], 60)
        self.assertAlmostEqual(result["sfdr_db"], 40)
        self.assertAlmostEqual(result["sinad_db"], -10 * math.log10(0.01**2 + 0.001**2))

    def test_rejects_noncoherent_window(self):
        with self.assertRaisesRegex(ValueError, "coherent tone"):
            measure(np.zeros(48000), 48000, 1000.25)
