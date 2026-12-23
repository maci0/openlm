"""Bench calibration for the OpenLM XIAO. Raw observations are saved with results."""

import argparse
import csv
import json
import math
import statistics
import time
from datetime import datetime, timezone
from pathlib import Path

STATIONS = (0, 5, 10, 15, 20, 15, 10, 5, 0)
NOMINAL = 25.4 / 600
# The firmware needs 6.6 s for ramp, sweep and return.
PHASE_SECONDS = 10
# Wider than two encoder counts, so positions read from the encoder are accepted.
STATION_MM = 0.1


def scale_fit(rows):
    if len(rows) != len(STATIONS) or any(
        abs(r["indicator_mm"] - s) > 0.25 for r, s in zip(rows, STATIONS)
    ):
        raise ValueError("Use the nine indicated stations in order, within 0.25 mm.")
    x = [r["counts"] for r in rows]
    y = [r["indicator_mm"] for r in rows]
    if not all(math.isfinite(v) for v in x + y):
        raise ValueError("Nonfinite sample")
    xc = statistics.mean(x)
    yc = statistics.mean(y)
    xx = sum((v - xc) ** 2 for v in x)
    if not xx:
        raise ValueError("No encoder movement")
    slope = sum((a - xc) * (b - yc) for a, b in zip(x, y)) / xx
    errors = [b - (yc + slope * (a - xc)) for a, b in zip(x, y)]
    pairs = max(abs(errors[i] - errors[-1 - i]) for i in range(4))
    passed = (
        abs(abs(slope) / NOMINAL - 1) <= 0.02
        and max(map(abs, errors)) <= 0.10
        and pairs <= 0.10
    )
    return {
        "accepted": passed,
        "mm_per_count": abs(slope),
        "indicator_sign": 1 if slope > 0 else -1,
        "errors_mm": errors,
        "max_reversal_difference_mm": pairs,
        "max_nominal_error_mm": max(
            abs((b - y[0]) - math.copysign(NOMINAL, slope) * (a - x[0]))
            for a, b in zip(x, y)
        ),
    }


def status(port, stops=None):
    """Read one telemetry line, collecting the reasons of any stop printed before it."""
    port.write(b"c")
    until = time.monotonic() + 1.5
    while time.monotonic() < until:
        line = port.readline().decode("ascii", errors="replace").strip()
        if stops is not None and line.startswith("off: "):
            stops.append(line)
        if line.startswith("cal1 "):
            fields = dict(t.split("=") for t in line.split()[1:])
            return {
                k: (
                    float(fields[k])
                    if k in ("mm_per_count", "period_mm")
                    else int(fields[k])
                )
                for k in (
                    "mode",
                    "counts",
                    "sweep",
                    "residual",
                    "mm_per_count",
                    "period_mm",
                )
            }
    raise ValueError(
        "No cal1 telemetry. Check port, USB cable and axis firmware revision."
    )


def capture_scale(port, record):
    print(
        "Switch motor bus OFF. Preload the indicator, zero it and keep its mount fixed."
    )
    for station in STATIONS:
        v = float(
            input(
                f"Move by hand near {station} mm. Enter the actual indicator reading in mm: "
            )
        )
        if not math.isfinite(v) or abs(v - station) > 0.25:
            raise ValueError("Reading outside station window.")
        samples = [status(port) for _ in range(3)]
        if any(s["mode"] != 0 for s in samples):
            raise ValueError("Drive must be OFF.")
        counts = [s["counts"] for s in samples]
        if max(counts) - min(counts) > 1:
            raise ValueError("Carriage moved during capture.")
        record["samples"].append(
            {"indicator_mm": v, "counts": statistics.median(counts)}
        )
    record.update(scale_fit(record["samples"]))


def capture_phase(port, record):
    if (
        input(
            "Remove indicator, center unloaded carriage, allow 30 mm either way, set 12 V / 0.3 A. Type ARM: "
        )
        != "ARM"
    ):
        raise ValueError("Alignment cancelled.")
    try:
        if status(port)["mode"] != 0:
            raise ValueError("Drive must start OFF.")
        port.write(b"a")
        stops = []
        until = time.monotonic() + PHASE_SECONDS
        while time.monotonic() < until:
            s = status(port, stops)
            record["samples"].append(
                dict(elapsed_s=PHASE_SECONDS - (until - time.monotonic()), **s)
            )
            if s["mode"] == 4:
                record.update(
                    accepted=True,
                    sweep_mm=s["sweep"] * s["mm_per_count"],
                    return_error_mm=s["residual"] * s["mm_per_count"],
                )
                return
            if s["mode"] == 0:
                raise ValueError(
                    f"Drive stopped itself ({stops[-1]})"
                    if stops
                    else "Drive reset during alignment. Check its USB supply."
                )
            time.sleep(0.05)
        raise ValueError("Alignment timed out.")
    finally:
        port.reset_input_buffer()
        port.write(b"!")
        if status(port)["mode"] != 0:
            raise ValueError(
                "Drive did not confirm OFF. Open the motor bus disconnect."
            )


def force_fit(rows, period):
    if not math.isfinite(period) or period <= 0:
        raise ValueError("Invalid electrical period")
    n = len(rows)
    if n < 12:
        raise ValueError(
            "Record at least 12 evenly spaced stations across one period, excluding the repeated endpoint."
        )
    gain = []
    for i, r in enumerate(rows):
        if (
            not all(math.isfinite(v) for v in r.values())
            or abs(r["x_mm"] - rows[0]["x_mm"] - period * i / n) > STATION_MM
        ):
            raise ValueError(
                f"Use finite measurements on equally spaced stations ({STATION_MM} mm tolerance)."
            )
        if not r["i_plus_a"] > 0 > r["i_minus_a"]:
            raise ValueError("Enter signed currents for both polarities.")
        gain.append((r["f_plus_n"] - r["f_minus_n"]) / (r["i_plus_a"] - r["i_minus_a"]))
    angles = [2 * math.pi * i / n for i in range(n)]
    a = 2 * sum(g * math.cos(t) for g, t in zip(gain, angles)) / n
    b = 2 * sum(g * math.sin(t) for g, t in zip(gain, angles)) / n
    dc = statistics.mean(gain)
    residuals = [
        g - dc - a * math.cos(t) - b * math.sin(t) for g, t in zip(gain, angles)
    ]
    return {
        "period_mm": period,
        "line_fundamental_n_per_a": math.hypot(a, b),
        "balanced_phase_peak_n_per_a": math.sqrt(3) / 2 * math.hypot(a, b),
        "residual_rms_n_per_line_a": math.sqrt(
            statistics.mean(r * r for r in residuals)
        ),
        "dc_n_per_line_a": dc,
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)
    for name in ("scale", "phase", "force", "apply-scale"):
        s = sub.add_parser(name)
        if name in ("scale", "phase"):
            s.add_argument("port")
        if name in ("force", "apply-scale"):
            s.add_argument("input", type=Path)
        if name == "force":
            s.add_argument("dimensions", type=Path)
        if name != "apply-scale":
            s.add_argument("report", type=Path)
            s.add_argument("--axis", required=True, help="Physical axis identifier")
    args = p.parse_args()
    if args.command == "apply-scale":
        r = json.loads(args.input.read_text())
        if r["command"] != "scale" or not r.get("accepted"):
            raise ValueError("Successful scale report required")
        fit = scale_fit(r["samples"])
        if not fit["accepted"]:
            raise ValueError("Recorded data failed scale checks")
        header = Path(__file__).parent / "src/encoder_override.h"
        tmp = header.with_suffix(".tmp")
        with tmp.open("w") as f:
            f.write(
                f"#pragma once\nconstexpr float mmPerCount = {fit['mm_per_count']:.9f}f;\n"
            )
        tmp.replace(header)
        print(
            f"Updated {header} for {r['axis']}. Rebuild and upload the xiao environment."
        )
        return
    r = {
        "command": args.command,
        "axis": args.axis,
        "utc": datetime.now(timezone.utc).isoformat(),
        "samples": [],
    }
    with args.report.open("x") as report:
        try:
            if args.command == "force":
                with args.input.open() as f:
                    for row in csv.DictReader(f):
                        values = {
                            k: float(row[k])
                            for k in (
                                "x_mm",
                                "i_plus_a",
                                "f_plus_n",
                                "i_minus_a",
                                "f_minus_n",
                            )
                        }
                        if not all(map(math.isfinite, values.values())):
                            raise ValueError("Nonfinite force sample")
                        r["samples"].append(values)
                r.update(
                    force_fit(
                        r["samples"], json.loads(args.dimensions.read_text())["period"]
                    )
                )
            else:
                import serial

                with serial.Serial(
                    args.port, 115200, timeout=0.2, write_timeout=1
                ) as port:
                    time.sleep(1)
                    port.reset_input_buffer()
                    initial = status(port)
                    r["initial"] = initial
                    if initial["mode"] != 0:
                        raise ValueError("Disarm the drive before calibration.")
                    (capture_phase if args.command == "phase" else capture_scale)(
                        port, r
                    )
        except BaseException as e:
            r.update(accepted=False, error=str(e) or type(e).__name__)
            raise
        finally:
            json.dump(r, report, indent=2, allow_nan=False)
    print(json.dumps({k: v for k, v in r.items() if k != "samples"}, indent=2))
    if r.get("accepted") is False:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
