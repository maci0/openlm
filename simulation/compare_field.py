"""Compare an unpowered shaft scan with the permanent-magnet model at the probe tip."""

import argparse
import csv
import json
from pathlib import Path

import numpy as np

if __package__:
    from .field import REMANENCE_T, shaft
else:
    from field import REMANENCE_T, shaft


def compare(d, samples):
    a = np.array(samples, dtype=float)
    if a.ndim != 2 or a.shape[1] != 3 or len(a) < 9 or not np.all(np.isfinite(a)):
        raise ValueError(
            "Provide at least nine finite axial_mm, transverse_mm, B_transverse_mT measurements."
        )
    z, x, observed = a.T
    if np.any(x <= 6.5) or np.ptp(x) > 0.25:
        raise ValueError(
            "Keep the sensor outside the 13 mm shaft and at a fixed positive transverse offset (within 0.25 mm)."
        )
    ordered = np.sort(z)
    if np.ptp(z) < d["period"] - 0.01 or np.any(np.diff(ordered) > d["period"] / 6):
        raise ValueError(
            "Cover at least one electrical period with station gaps of at most one sixth of the period."
        )
    points = np.column_stack((x, np.zeros(len(x)), z)) / 1000
    predicted = shaft(d).getB(points)[:, 0] * 1000
    if np.ptp(predicted) < 1:
        raise ValueError("Modeled scan has less than 1 mT variation.")
    scale, bias = np.linalg.lstsq(
        np.column_stack((predicted, np.ones(len(x)))), observed, rcond=None
    )[0]
    residual = observed - predicted
    return {
        "model_remanence_T": REMANENCE_T,
        "signed_amplitude_ratio": float(scale),
        "bias_mT": float(bias),
        "raw_rms_mT": float(np.sqrt(np.mean(residual**2))),
        "fitted_rms_mT": float(
            np.sqrt(np.mean((observed - scale * predicted - bias) ** 2))
        ),
        "samples": [
            {
                "axial_mm": zv,
                "transverse_mm": xv,
                "measured_mT": b,
                "model_mT": p,
                "error_mT": e,
            }
            for zv, xv, b, p, e in zip(z, x, observed, predicted, residual)
        ],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("dimensions", "measurements", "report"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--axis", required=True)
    args = parser.parse_args()
    with args.measurements.open() as f:
        samples = [
            [float(row[k]) for k in ("axial_mm", "transverse_mm", "B_transverse_mT")]
            for row in csv.DictReader(f)
        ]
    r = compare(json.loads(args.dimensions.read_text()), samples)
    r.update(axis=args.axis, dimensions=str(args.dimensions))
    with args.report.open("x") as f:
        json.dump(r, f, indent=2, allow_nan=False)
    print(
        f"Signed amplitude ratio {r['signed_amplitude_ratio']:.4f}; raw RMS error {r['raw_rms_mT']:.3f} mT"
    )
