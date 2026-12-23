"""Conditional TL-7230 winding estimates. Run from any directory with the simulation environment."""

import csv
from pathlib import Path

import numpy as np
from scipy.special import ellipe, ellipk

if __package__:
    from .field import shaft
else:
    from field import shaft

PERIOD = 0.020
WAVENUMBER = 2 * np.pi / PERIOD
MU0 = 4e-7 * np.pi
RHO25 = 1.724e-8 * (1 + 0.00393 * 5)


def magnet_harmonic():
    """Peak radial field fundamental versus radius, from the central electrical period."""
    magnets = shaft({"count": 24, "magnet_length_mm": 10})
    radii = np.linspace(0.00675, 0.014, 160)
    z = np.arange(96) / 96 * PERIOD - PERIOD / 2
    rr, zz = np.meshgrid(radii, z, indexing="ij")
    p = np.column_stack((rr.ravel(), np.zeros(rr.size), zz.ravel()))
    b = magnets.getB(p)[:, 0].reshape(rr.shape)
    return radii, abs(2 * np.mean(b * np.exp(-1j * WAVENUMBER * z), axis=1))


def winding(wire, pitch):
    """Turn centers, in winding order, for square-packed layers with reversing traverse."""
    insulated = wire + 0.000025
    across = int((pitch - 0.00025) / insulated)
    layers = int((0.014 - 0.007) / insulated)
    layer, col = np.indices((layers, across))
    col = np.where(layer % 2, across - 1 - col, col)
    return (
        0.007 + (layer.ravel() + 0.5) * insulated,
        (col.ravel() - (across - 1) / 2) * insulated,
    )


def inductance(r, z, wire, n, pitch):
    """Average balanced-mode inductance from the full three-phase partial-inductance matrix."""
    mutual = []
    radius_product = r[:, None] * r
    for offset in range(n):
        dz = z[:, None] - z + offset * pitch
        m = 4 * radius_product / ((r[:, None] + r) ** 2 + dz**2)
        if offset == 0:
            np.fill_diagonal(m, 0.5)
        pair = MU0 * np.sqrt(radius_product / m) * ((2 - m) * ellipk(m) - 2 * ellipe(m))
        if offset == 0:
            np.fill_diagonal(pair, MU0 * r * (np.log(8 * r / (wire / 2)) - 1.75))
        mutual.append(pair.sum())
    index = np.arange(n)
    mat = np.asarray(mutual)[np.abs(index[:, None] - index)]
    # Balanced normalized phase currents through each coil, including winding polarity.
    theta = index * WAVENUMBER * pitch
    return (
        np.cos(theta) @ mat @ np.cos(theta) + np.sin(theta) @ mat @ np.sin(theta)
    ) / 3


def solve():
    radius, br = magnet_harmonic()
    rows = []
    for sixths in (1, 2, 4, 5):
        pitch = PERIOD * sixths / 6
        for n in range(3, 19, 3):
            if n * pitch > 0.072:
                continue
            for wire_mm in np.arange(24, 66) / 100:
                wire = wire_mm / 1000
                r, z = winding(wire, pitch)
                count = np.arange(1, len(r) + 1)
                phase_R = (
                    RHO25 * (n / 3) * np.cumsum(2 * np.pi * r) / (np.pi * wire**2 / 4)
                )
                per_turn = (
                    2
                    * np.pi
                    * r
                    * np.interp(r, radius, br)
                    * np.exp(1j * WAVENUMBER * z)
                )
                peak_K = n / 2 * np.abs(np.cumsum(per_turn))
                for label, factor in [("phase peak", 1), ("phase RMS", np.sqrt(2))]:
                    k = peak_K * factor
                    near = (abs(phase_R / 2.3 - 1) <= 0.05) & (
                        abs(k / 4.34 - 1) <= 0.05
                    )
                    for idx in np.flatnonzero(near):
                        turns = int(count[idx])
                        L = inductance(r[:turns], z[:turns], wire, n, pitch)
                        err = max(
                            abs(phase_R[idx] / 2.3 - 1),
                            abs(k[idx] / 4.34 - 1),
                            abs(L / 0.000932 - 1),
                        )
                        rows.append(
                            {
                                "current_basis": label,
                                "coils": n,
                                "coil_pitch_mm": pitch * 1000,
                                "active_length_mm": n * pitch * 1000,
                                "turns_per_coil": turns,
                                "bare_wire_mm": wire_mm,
                                "coil_OD_mm": (r[idx] + (wire + 0.000025) / 2) * 2000,
                                "phase_ohm": phase_R[idx],
                                "catalog_basis_N_per_A": k[idx],
                                "balanced_uH": L * 1e6,
                                "phase_peak_flux_mWb": peak_K[idx]
                                / (1.5 * WAVENUMBER)
                                * 1000,
                                "max_relative_error": err,
                            }
                        )
    return sorted(rows, key=lambda row: row["max_relative_error"])


if __name__ == "__main__":
    rows = solve()
    assert rows and all(r["balanced_uH"] > 0 for r in rows)
    with Path(__file__).with_name("winding-candidates.csv").open("w") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)
    for basis in ("phase peak", "phase RMS"):
        subset = [r for r in rows if r["current_basis"] == basis]
        if subset:
            print(subset[0])
