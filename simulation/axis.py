"""Finite, alternating, axially magnetized cylinders and annular copper packs. SI."""

from pathlib import Path

import numpy as np

if __package__:
    from .field import shaft
else:
    from field import shaft
import matplotlib.pyplot as plt


def simulate(d, out):
    positions = np.linspace(
        -(d["stack"] / 2 - 15) / 1000,
        (d["stack"] / 2 - 15) / 1000,
        round(2 * (d["stack"] - 30)) + 1,
    )
    magnets = shaft(d)
    centers = (np.arange(6) - 2.5) * d["pitch"] / 1000
    z = np.arange(positions.min() - 0.03, positions.max() + 0.031, 0.0001)

    def phase_force(n):
        pack = np.zeros((len(positions), 6))
        for r in d["bore_mm"] / 2000 + (np.arange(n) + 0.5) * d["radial"] / 1000 / n:
            obs = np.column_stack((np.full_like(z, r), np.zeros_like(z), z))
            radial = magnets.getB(obs)[:, 0]
            for dz in ((np.arange(n) + 0.5) / n - 0.5) * 0.00625:
                sample = positions[:, None] + centers + dz
                pack -= d["turns"] * 2 * np.pi * r * np.interp(sample, z, radial) / n**2
        # Physical order C-, B+, A-, C+, B-, A+. One amp flows in each series pair.
        return np.column_stack(
            (pack[:, 5] - pack[:, 2], pack[:, 1] - pack[:, 4], pack[:, 3] - pack[:, 0])
        )

    def amplitudes(phase):
        # Balanced sinusoidal current vector, 1 A peak per phase. Fit angle at center only.
        axes = np.arange(3) * 2 * np.pi / 3
        response = phase @ np.exp(1j * axes)
        angle = np.unwrap(np.angle(response))
        mid = len(angle) // 2
        sign = np.sign(angle[mid + 1] - angle[mid])
        applied = angle[mid] + sign * 2 * np.pi * (positions - positions[mid]) / (
            d["period"] / 1000
        )
        return np.real(response * np.exp(-1j * applied))

    force = amplitudes(phase_force(16))
    coarse = amplitudes(phase_force(8))
    use = abs(positions) <= d["travel_mm"] / 2000
    assert max(abs(force - coarse)) < 0.03 and min(force[use]) > 0
    R = 2 * d["coil_r"]
    np.savetxt(
        out / "force.csv",
        np.column_stack((positions * 1000, force)),
        delimiter=",",
        header="x_mm,force_N_at_1A_phase_peak",
        comments="",
    )
    fig, ax = plt.subplots(2, 1, figsize=(8, 7), layout="constrained")
    ax[0].plot(positions * 1000, force)
    ax[0].axvspan(-d["travel_mm"] / 2, d["travel_mm"] / 2, alpha=0.12)
    ax[0].set(xlabel="Carriage center (mm)", ylabel="Axial thrust at 1 A peak (N)")
    # Lumped copper-only transient; both heat-transfer cases are assumptions.
    mass = 6 * d["wire_m"] * np.pi * (0.00033 / 2) ** 2 * 8960
    for rth in (5, 15, 30):
        temp = 25.0
        ts = np.arange(0, 601, 0.1)
        history = []
        for t in ts:
            history.append(temp)
            power = 1.5 * 0.5**2 * R * (1 + 0.00393 * (temp - 25))
            temp += 0.1 * (power - (temp - 25) / rth) / (mass * 385)
        ax[1].plot(ts, history, label=f"{rth} K/W")
    ax[1].set(
        xlabel="Time at 0.5 A phase peak (s)",
        ylabel="Predicted copper temperature (°C)",
    )
    ax[1].legend()
    fig.savefig(out / "force-temperature.png", dpi=150)
    print(
        f"central {d['travel_mm']} mm: {min(force[use]):.3f}..{max(force[use]):.3f} N/A peak; grid difference {max(abs(force - coarse)):.4f} N; copper {mass * 1000:.1f} g"
    )
    # Small-signal jog after alignment. Use reciprocal back EMF for balanced drive.
    # With phase peak current convention F=K*i_q and electrical power=1.5*e_q*i_q.
    fig, ax = plt.subplots(figsize=(8, 4), layout="constrained")
    for load in (0.20, 0.50):
        x = v = iq = measured_v = previous = command = integral = 0.0
        dt = 0.000025
        xs = []
        ts = []
        stop = False
        for index in range(40001):
            t = index * dt
            if index % 40 == 0:  # 1 ms encoder/control sample
                sensed = round(x / 0.000042333333) * 0.000042333333
                measured_v += (0.001 / 0.013) * (
                    (sensed - previous) / 0.001 - measured_v
                )
                previous = sensed
                error = (0.001 if t >= 0.05 else 0) - sensed
                if abs(error) > 0.000085:
                    integral = np.clip(integral + 1600 * error * 0.001, -3.0, 3.0)
                command = np.clip(400 * error + integral - 20 * measured_v, -3.0, 3.0)
                stop |= abs(error) > 0.003 or abs(sensed) > 0.007
                xs.append(x * 1000)
                ts.append(t)
            kf = np.interp(x, positions, force)
            # Assumed 2 mH per phase, 0.4 N s/m viscous drag and 0.5 N dry friction.
            iq += dt * ((0 if stop else command) - R * iq - (kf / 1.5) * v) / 0.002
            v += dt * (kf * iq - 0.4 * v) / load
            v = np.sign(v) * max(abs(v) - dt * 0.5 / load, 0)
            x += dt * v
        ax.plot(ts, xs, label=f"{load:.2f} kg")
        print(f"{load:.2f} kg, 1 mm jog: peak {max(xs):.3f} mm, final {xs[-1]:.3f} mm")
        assert not stop and abs(xs[-1] - 1) < 0.13
    ax.axhline(1, color="gray", linestyle=":")
    ax.set(xlabel="Time (s)", ylabel="Travel (mm)")
    ax.legend()
    fig.savefig(out / "bench-jog.png", dpi=150)


if __name__ == "__main__":
    import json

    root = Path(__file__).resolve().parents[1]
    profile = root / "dimensions.json"
    if profile.exists():
        dims = json.loads(profile.read_text())
    else:
        import sys

        sys.path.insert(0, str(root))
        from axis_design import Design

        dims = Design(
            **json.loads((root / "profiles/reference.json").read_text())
        ).dimensions()
    simulate(dims, Path(__file__).parent)
