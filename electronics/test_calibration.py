import math
import unittest
from unittest.mock import patch

from calibrate import NOMINAL, STATIONS, capture_phase, force_fit, scale_fit


class FakeDrive:
    """Answers like the firmware and goes through the given modes, one per request."""

    def __init__(self, modes, reason=None):
        self.modes = iter(modes)
        self.mode = 0
        self.reason = reason
        self.lines = []

    def reset_input_buffer(self):
        self.lines.clear()

    def write(self, data):
        if data == b"!":
            self.mode, self.modes = 0, iter(())
            self.lines.append(b"off: requested\r\n")
        elif data == b"c":
            previous, self.mode = self.mode, next(self.modes, self.mode)
            if previous and not self.mode and self.reason:
                self.lines.append(f"off: {self.reason}\r\n".encode())
            self.lines.append(
                f"cal1 mode={self.mode} counts=12 sweep=95 residual=-3 "
                f"mm_per_count={NOMINAL:.9f} period_mm=40.00000\r\n".encode()
            )

    def readline(self):
        return self.lines.pop(0) if self.lines else b""


class CalibrationTests(unittest.TestCase):
    def test_reversed_scale_and_drift(self):
        rows = [
            {"indicator_mm": x, "counts": 820 - round(x / NOMINAL)} for x in STATIONS
        ]
        fit = scale_fit(rows)
        self.assertTrue(fit["accepted"])
        self.assertEqual(fit["indicator_sign"], -1)
        rows[-1]["counts"] += 4
        self.assertFalse(scale_fit(rows)["accepted"])

    def test_force_with_preload_and_unequal_currents(self):
        rows = []
        for i in range(16):
            gain = 8 * math.cos(2 * math.pi * i / 16 + 0.4)
            rows.append(
                {
                    "x_mm": 2.5 * i,
                    "i_plus_a": 0.21,
                    "i_minus_a": -0.19,
                    "f_plus_n": 1 + 0.21 * gain,
                    "f_minus_n": 1 - 0.19 * gain,
                }
            )
        fit = force_fit(rows, 40)
        self.assertAlmostEqual(fit["balanced_phase_peak_n_per_a"], 4 * math.sqrt(3))
        self.assertAlmostEqual(fit["residual_rms_n_per_line_a"], 0)
        with self.assertRaises(ValueError):
            force_fit(rows, 44)
        # Positions read from the encoder land on whole counts.
        for r in rows:
            r["x_mm"] = round(r["x_mm"] / NOMINAL) * NOMINAL
        self.assertAlmostEqual(
            force_fit(rows, 40)["balanced_phase_peak_n_per_a"], 4 * math.sqrt(3)
        )
        rows[5]["x_mm"] += 0.15
        with self.assertRaises(ValueError):
            force_fit(rows, 40)

    def test_phase_capture(self):
        def run(modes, reason=None):
            record = {"samples": []}
            with (
                patch("builtins.input", return_value="ARM"),
                patch("builtins.print"),
                patch("time.sleep"),
            ):
                capture_phase(FakeDrive(modes, reason), record)
            return record

        accepted = run([0, 1, 2, 3, 4])
        self.assertTrue(accepted["accepted"])
        self.assertAlmostEqual(accepted["sweep_mm"], 95 * NOMINAL)
        with self.assertRaisesRegex(ValueError, "sweep outside 3 to 5 mm"):
            run([0, 1, 2, 0], "sweep outside 3 to 5 mm")
        with self.assertRaisesRegex(ValueError, "reset"):
            run([0, 1, 0])
        with self.assertRaisesRegex(ValueError, "must start OFF"):
            run([4])
