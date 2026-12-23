"""Generate a dimension-matched fabrication package into a new directory."""

import argparse
import csv
import json
import math
import re
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import quote

from axis_design import Design
from manual.render import render as render_manual
from mechanical.parts import generate
from simulation.axis import simulate
from simulation.field import field_map

ROOT = Path(__file__).resolve().parent


def substitute(text: str, substitutions: dict[str, str]) -> str:
    """Replace in one pass, longest first, so inserted values are never replaced again."""
    for old in substitutions:
        if old not in text:
            raise ValueError(f"Missing source text: {old}")
    pattern = "|".join(
        re.escape(old) for old in sorted(substitutions, key=len, reverse=True)
    )
    return re.sub(pattern, lambda m: substitutions[m[0]], text)


def without_local_files(folder, names):
    """Leave out build products and one axis's own calibration files."""
    local = {".pio", ".gitignore", "__pycache__", "encoder_override.h"}
    if Path(folder) == ROOT / "electronics":
        local |= {n for n in names if n.endswith((".json", ".csv"))}
    return local & set(names)


def parts_list(d):
    """BOM.csv rows with the quantities and sizes of one design."""
    with (ROOT / "BOM.csv").open(newline="") as f:
        rows = list(csv.DictReader(f))

    def update(name, quantity, spec, search=None):
        row = next(r for r in rows if r["Part"] == name)
        row.update({"Buy quantity": quantity, "Required variant or size": spec})
        if search:
            row["Supplier product or configurator"] = ""
            row["AliExpress search (verify variant)"] = (
                "https://www.aliexpress.com/w/wholesale-"
                + quote(search.replace(" ", "-"))
                + ".html"
            )

    m = d["magnet_length_mm"]
    update(
        "Axial cylinder magnets",
        f"{d['count']} + 1 spare",
        f"N42 NdFeB, Ø12 × {m:g} mm, poles on flat ends",
        f"N42 12x{m:g}mm axial cylinder magnet" if m != 20 else None,
    )
    update(
        "Shaft tube",
        "1",
        f"K&S 3912, 13 OD × 12.1 ID × 1000 mm; cut {d['tube']:g} mm",
    )
    update(
        "Rail and long block",
        "1",
        f"MGN12H, {d['rail_mm']:g} mm, installed height 13 mm, 20 × 20 mm M3 pattern",
        f"MGN12H {d['rail_mm']:g}mm rail carriage" if d["rail_mm"] != 300 else None,
    )
    update(
        "Rail screws",
        f"{math.ceil(d['rail_mm'] / 25)} sets",
        "M3 × 20 socket head, nuts and washers; verify head seats below rail top",
    )
    update(
        "Base",
        "1",
        f"Flat {d['base']:g} × 120 × 12 mm sealed plywood or phenolic; through-bolt rail; feet or spacers that clear the nuts below",
    )
    strip = math.ceil(max(d["tube"] + 25, d["rail_mm"]) / 25.4)
    update(
        "Optical scale",
        "1",
        f"US Digital LIN-150, non-index, select ≥{strip} inches; match 150 LPI",
    )
    # Six coils plus a fifth for leads and rejects, rounded up to 10 m.
    wire = 10 * math.ceil(0.72 * d["wire_m"])
    update(
        "Enamelled copper",
        "125 g",
        f"0.33–0.335 mm bare, finished OD ≤0.375 mm; {wire} m minimum",
    )
    return rows


def make(profile, out):
    config = json.loads(profile.read_text())
    d = Design(**config).dimensions()
    if out.exists():
        raise ValueError(f"Destination already exists: {out}")
    out.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=out.parent) as temp:
        build = Path(temp) / "build"
        mesh = build / "mechanical/stl"
        mesh.mkdir(parents=True)
        plots = build / "simulation"
        plots.mkdir()
        generate(d, mesh)
        simulate(d, plots)
        field_map(d, plots)
        shutil.copytree(
            ROOT / "electronics",
            build / "electronics",
            ignore=without_local_files,
        )
        (build / "electronics/src/geometry.h").write_text(
            f"#pragma once\nconstexpr float electricalPeriodMm = {float(d['period'])}f;\n"
            f"constexpr int windingTurns = {d['turns']};\n"
        )
        rows = parts_list(d)
        with (build / "BOM.csv").open("w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=rows[0].keys())
            w.writeheader()
            w.writerows(rows)
        (build / "profile.json").write_text(json.dumps(config, indent=2) + "\n")
        (build / "dimensions.json").write_text(json.dumps(d, indent=2) + "\n")
        (build / "BUILD.md").write_text(f"""# Dimensions for this build

Use this cut list with the illustrated manual, assembly notes and wiring instructions in this package. All dimensions apply to this profile.

| Feature | Generated value |
|---|---|
| Working travel / rail | {d["travel_mm"]:g} / {d["rail_mm"]:g} mm |
| Base | {d["base"]:g} × 120 × 12 mm |
| Shaft | {d["count"]} axial magnets Ø12 × {d["magnet_length_mm"]:g} mm; sleeve cut {d["tube"]:g} mm; 18 mm end plugs |
| End mounts | {d["support_spacing"]:g} mm center distance; shaft center {d["axis_height_mm"]:g} mm above base |
| Winder | Finished arbor Ø{d["bore_mm"]:g} mm with release film; 6.25 mm between cheeks |
| Winding | {d["turns"]} turns each; {d["wire_m"]:.2f} m per coil; roughly {d["coil_r"]:.2f} Ω per coil |
| Coil stack | {d["pitch"]:g} mm pitch; {d["pitch"] - 6.25:.2f} mm nominal shim; {d["pack"]:.2f} mm stack |
| Expected OD / cradle ID | {d["bore_mm"] + 2 * d["radial"]:.2f} / {d["bore_mm"] + 2 * d["radial"] + 1.15:.2f} mm |
| Electrical repeat / line resistance | {d["period"]:g} mm / {4 * d["coil_r"]:.2f} Ω |
| Calculated sleeve sag | {d["sag"]:.3f} mm, simply supported and uniformly loaded |

Print the STLs here and flash the electronics directory from this build. The STEP shows the motor at mid-travel with rail and block envelopes. Read simulation/force.csv for this variant's predicted force at 1 A peak. The optical scale still gives 600 counts per inch. For the two-phase gauge test use 1.155 × measured DC current × local modeled force constant for the expected peak.

[Illustrated assembly manual](assembly.html) · [Assembly notes](ASSEMBLY.md) · [Electronics](ELECTRONICS.md) · [Parts](BOM.csv) · [License](LICENSE)
""")
        for name in ("parts.py", "powered.py"):
            shutil.copy(ROOT / "mechanical" / name, build / "mechanical" / name)
        shutil.copy(ROOT / "POWERED-WINDER.md", build / "POWERED-WINDER.md")
        shutil.copy(ROOT / "simulation/axis.py", plots / "axis.py")
        shutil.copy(ROOT / "simulation/field.py", plots / "field.py")
        shutil.copy(ROOT / "simulation/compare_field.py", plots / "compare_field.py")
        shutil.copy(ROOT / "requirements.txt", build / "requirements.txt")
        shutil.copy(ROOT / "LICENSE", build / "LICENSE")
        assembly = (ROOT / "ASSEMBLY.md").read_text()
        layers, remainder = divmod(d["turns"], 16)
        substitutions = {
            "42 mm above": f"{d['axis_height_mm']:g} mm above",
            "14.25 mm": f"{d['bore_mm']:g} mm",
            "249 turns": f"{d['turns']} turns",
            "15 full layers of 16 and a final 9": f"{layers} full layers of 16"
            + (f" and a final {remainder}" if remainder else ""),
            "14.25 × 6.25 × 26.25": f"{d['bore_mm']:g} × 6.25 × {d['bore_mm'] + 2 * d['radial']:.2f}",
            "27.4 mm": f"{d['bore_mm'] + 2 * d['radial'] + 1.15:.2f} mm",
            "3.0–3.3 Ω": f"{d['coil_r']:.2f} Ω",
            "6.8 mm center": f"{d['pitch']:g} mm center",
            "0.55 mm": f"{d['pitch'] - 6.25:.2f} mm",
            "34 mm": f"{5 * d['pitch']:g} mm",
            "12–13 Ω": f"{4 * d['coil_r']:.2f} Ω",
            "276 mm tube": f"{d['tube']:g} mm tube",
            "Insert 12 axially": f"Insert {d['count']} axially",
            "240 mm": f"{d['stack']:g} mm",
            "300 mm rail": f"{d['rail_mm']:g} mm rail",
            "350 mm base": f"{d['base']:g} mm base",
            "262 mm center": f"{d['support_spacing']:g} mm center",
            "±75 mm": f"±{d['travel_mm'] / 2:g} mm",
            "0.625 mm nominal": f"{(d['bore_mm'] - 13) / 2:.3f} mm nominal",
            "every 40 mm": f"every {d['period']:g} mm",
        }
        (build / "ASSEMBLY.md").write_text(substitute(assembly, substitutions))
        wiring = (ROOT / "ELECTRONICS.md").read_text()
        substitutions = {
            "across 40 mm": f"across {d['period']:g} mm",
            "roughly 2.1 N (1.155 × 0.20 A × about 9.3 N/A)": "1.155 × 0.20 A × the local force constant from simulation/force.csv",
        }
        (build / "ELECTRONICS.md").write_text(substitute(wiring, substitutions))
        render_manual(build, d)
        build.rename(out)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profile", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    try:
        make(args.profile, args.output)
    except (OSError, ValueError, TypeError) as e:
        parser.exit(2, f"{e}\n")
