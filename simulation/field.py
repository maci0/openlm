"""Axisymmetric magnet and winding fields. All Magpylib coordinates are SI."""

import argparse
import csv
import gzip
import json
from pathlib import Path

import magpylib as mag
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle

REMANENCE_T = 1.30
# Shaft coordinate increases from slot 1 to slot 6.
SLOT_PHASE = np.array([2, 1, 0, 2, 1, 0])
SLOT_SIGN = np.array([-1, 1, -1, 1, -1, 1])


def shaft(d):
    length = d["magnet_length_mm"] / 1000
    return mag.Collection(
        *[
            mag.magnet.Cylinder(
                polarization=(0, 0, REMANENCE_T * (-1) ** i),
                dimension=(0.012, length),
                position=(0, 0, (i - (d["count"] - 1) / 2) * length),
            )
            for i in range(d["count"])
        ]
    )


def winding_field(d, points, center, phase_currents, grid):
    flux = np.zeros_like(points)
    for i, (p, sign) in enumerate(zip(SLOT_PHASE, SLOT_SIGN)):
        slot_z = center + (i - 2.5) * d["pitch"] / 1000
        for fraction_r in (np.arange(grid) + 0.5) / grid:
            radius = (d["bore_mm"] / 2 + fraction_r * d["radial"]) / 1000
            for fraction_z in (np.arange(grid) + 0.5) / grid - 0.5:
                loop = mag.current.Circle(
                    current=phase_currents[p] * sign * d["turns"] / grid**2,
                    diameter=radius * 2,
                    position=(0, 0, slot_z + fraction_z * d["width"] / 1000),
                )
                flux += loop.getB(points)
    return flux


def field_map(d, out, position_mm=0.0, peak_a=1.0, angle_deg=0.0):
    if (
        not np.all(np.isfinite([position_mm, peak_a, angle_deg]))
        or abs(position_mm) > d["travel_mm"] / 2
        or peak_a < 0
    ):
        raise ValueError(
            "Choose a finite position inside the working stroke and a nonnegative peak current"
        )
    out.mkdir(parents=True, exist_ok=True)
    # Coordinates in the figure are axial z and signed transverse x at y=0.
    end = np.ceil(d["stack"] / 2) + 12
    zs = np.arange(-end, end + 0.5, 1.0)
    xs = np.arange(-25.0, 25.01, 0.5)
    zz, xx = np.meshgrid(zs, xs)
    pts = np.column_stack((xx.ravel(), np.zeros(xx.size), zz.ravel())) / 1000
    pm = shaft(d).getB(pts).reshape(*xx.shape, 3)
    phases = peak_a * np.cos(np.deg2rad(angle_deg) - np.arange(3) * 2 * np.pi / 3)
    coils = np.array([position_mm + (i - 2.5) * d["pitch"] for i in range(6)])
    inside = np.zeros(xx.shape, dtype=bool)
    for coil in coils:
        inside |= (
            (abs(zz - coil) <= d["width"] / 2)
            & (abs(xx) >= d["bore_mm"] / 2)
            & (abs(xx) <= d["bore_mm"] / 2 + d["radial"])
        )
    wf = np.full(pm.shape, np.nan)
    wf[~inside] = winding_field(d, pts[~inside.ravel()], position_mm / 1000, phases, 6)
    # The ideal sharp magnet edges and shared end faces have ambiguous boundary values.
    radius = abs(xx)
    axial_edge = np.isclose(
        np.mod(zz + d["stack"] / 2, d["magnet_length_mm"]), 0, atol=1e-8
    )
    boundary = (np.isclose(radius, 6) & (abs(zz) <= d["stack"] / 2)) | (
        axial_edge & (radius <= 6) & (abs(zz) <= d["stack"] / 2)
    )
    pm[boundary] = np.nan
    total = pm + wf
    with gzip.open(out / "magnetic-field.csv.gz", "wt", newline="") as f:
        w = csv.writer(f)
        w.writerow(
            [
                "axial_mm",
                "transverse_mm",
                "pm_axial_T",
                "pm_transverse_T",
                "coil_axial_T",
                "coil_transverse_T",
                "total_axial_T",
                "total_transverse_T",
            ]
        )
        table = np.column_stack(
            [zz.ravel(), xx.ravel()]
            + [b[:, :, k].ravel() for b in (pm, wf, total) for k in (2, 0)]
        )
        np.savetxt(f, table, delimiter=",", fmt="%.8g")
    # Independent closed-form on-axis check away from end faces.
    ztest = (d["stack"] / 2 + 8.31) / 1000
    length = d["magnet_length_mm"] / 1000
    expected = 0
    for i in range(d["count"]):
        dist = ztest - (i - (d["count"] - 1) / 2) * length
        lo, hi = dist - length / 2, dist + length / 2
        expected += (
            REMANENCE_T
            * (-1) ** i
            / 2
            * (hi / np.hypot(0.006, hi) - lo / np.hypot(0.006, lo))
        )
    assert np.isclose(shaft(d).getB((0, 0, ztest))[2], expected, rtol=1e-8)
    # Far from copper, compare packet discretizations without singular self-fields.
    witness = np.array(
        [[0.018, 0, position_mm / 1000], [0.004, 0, position_mm / 1000 + 0.008]]
    )
    coarse = winding_field(d, witness, position_mm / 1000, phases, 6)
    fine = winding_field(d, witness, position_mm / 1000, phases, 12)
    diff = float(np.max(np.linalg.norm(coarse - fine, axis=1)))
    assert diff < 0.0005 * max(peak_a, 1)
    meta = {
        "position_mm": position_mm,
        "phase_peak_A": peak_a,
        "electrical_angle_deg": angle_deg,
        "phase_currents_A": phases.tolist(),
        "remanence_T": REMANENCE_T,
        "grid_spacing_mm": {"axial": 1, "transverse": 0.5},
        "coil_refinement_witness_difference_T": diff,
    }
    (out / "magnetic-field.json").write_text(json.dumps(meta, indent=2) + "\n")
    fig, axes = plt.subplots(3, 1, figsize=(11, 9), layout="constrained")
    for ax, b, title in zip(
        axes,
        [pm, wf, total],
        ["Permanent magnets", "Winding contribution", "Combined field"],
    ):
        bz, bx = b[:, :, 2], b[:, :, 0]
        # Keep all magnet ends visible in the first panel, zoom to the mover below.
        keep = (
            np.ones(zs.shape, dtype=bool)
            if ax is axes[0]
            else abs(zs - position_mm) <= 42
        )
        magnitude = np.hypot(bz[:, keep], bx[:, keep])
        plot = ax.pcolormesh(
            zs[keep],
            xs,
            magnitude,
            shading="auto",
            cmap="viridis",
            vmin=0,
            vmax=max(np.nanpercentile(magnitude, 98), 1e-6),
        )
        fig.colorbar(plot, ax=ax, label="|B| (T)", extend="max")
        if np.nanmax(magnitude) > 0:
            ax.streamplot(
                zs[keep],
                xs,
                np.ma.masked_invalid(bz[:, keep]),
                np.ma.masked_invalid(bx[:, keep]),
                density=(1.6, 0.85),
                color="white",
                linewidth=0.45,
                arrowsize=0.65,
            )
        for coil in coils:
            for sign in (-1, 1):
                lower = (
                    d["bore_mm"] / 2 if sign == 1 else -d["bore_mm"] / 2 - d["radial"]
                )
                ax.add_patch(
                    Rectangle(
                        (coil - d["width"] / 2, lower),
                        d["width"],
                        d["radial"],
                        fill=False,
                        edgecolor="orange",
                        lw=0.9,
                    )
                )
        ax.set_xlim(zs[keep][[0, -1]])
        ax.set_ylim(-25, 25)
        ax.set_aspect("equal")
        ax.set_title(title, loc="left")
        ax.set_ylabel("Transverse (mm)")
    axes[-1].set_xlabel("Position along shaft (mm)")
    fig.suptitle(
        f"Magnet and winding fields at {position_mm:g} mm   |   A/B/C = "
        + ", ".join(f"{v:.2f}" for v in phases)
        + " A"
    )
    fig.savefig(out / "magnetic-field.png", dpi=155)
    plt.close(fig)
    return meta


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "dimensions", type=Path, help="dimensions.json in a generated design"
    )
    parser.add_argument("output", type=Path)
    parser.add_argument("--position-mm", type=float, default=0)
    parser.add_argument("--peak-a", type=float, default=1)
    parser.add_argument("--angle-deg", type=float, default=0)
    a = parser.parse_args()
    field_map(
        json.loads(a.dimensions.read_text()),
        a.output,
        a.position_mm,
        a.peak_a,
        a.angle_deg,
    )
