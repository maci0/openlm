# What the model predicts

[Run the model](simulation/axis.py) · [Force table](simulation/force.csv) · [Force and thermal plots](simulation/force-temperature.png) · [Closed-loop jog](simulation/bench-jog.png)

The reference shaft has twelve 12 × 20 mm cylinders with alternating axial polarization. Each coil contains 249 circumferential turns in an annular rectangle. Magpylib evaluates the finite cylinders' magnetostatic field. The solver integrates axial Lorentz force from the radial field over the winding pack, combines the signed series pairs, and applies balanced sinusoidal phase currents. It sets the electrical offset once at the center. A 16 × 16 midpoint grid and an 8 × 8 grid differed by at most 0.0026 N at 1 A. This checks integration convergence. Remanence (assumed 1.30 T), actual turn distribution and as-built geometry dominate that numerical difference. [Magpylib](https://magpylib.readthedocs.io/) · [Tubular machine field analysis](https://doi.org/10.1109/20.764898)

| Reference result | Interpretation |
|---|---|
| 9.06–9.47 N at 1 A peak phase current | Prediction over central ±75 mm. About 4.4% peak-to-peak variation relative to the midpoint of the range. Finite ends are included. |
| 6.44 Ω nominal per phase | Two coils in series. At 1 A peak balanced phase current, total copper loss is about 9.66 W. At 0.5 A it is about 2.42 W cold. |
| About 4.3 N at the commissioning voltage ceiling | Approximate stationary thrust at 3 V phase amplitude and room-temperature resistance. Driver dead time and friction reduce available thrust. |
| 0.20 and 0.50 kg, 1 mm step | With 0.5 N of dry friction the model stops at 0.954 mm (0.20 kg) and 0.955 mm (0.50 kg) after 1 s. The controller leaves errors up to 0.085 mm alone, which is two encoder counts, so the integral does not hunt. |

The transient model integrates winding current, back EMF and carriage motion with a 25 µs step. The controller samples quantized position at 1 ms and applies the same proportional and integral gains, velocity filter and voltage clamp used for the jog firmware. It starts aligned. Phase inductance (2 mH), viscous drag (0.4 N·s/m), dry friction (0.5 N) and payload are assumed. Breakaway friction above the running value, PWM switching, structural vibration, current sampling delays, misalignment and cable drag require physical measurement.

The temperature sweep uses copper mass and heat capacity, temperature-dependent resistance and three assumed winding-to-air thermal resistances, 5, 15 and 30 K/W. The traces illustrate sensitivity to potting and mounting. They cannot establish a continuous rating. In the stationary aluminium sleeve the field of the fixed magnets is static. The driven travelling armature field can induce sleeve currents. Conductive moving fittings can also see the fixed magnet field change. The magnetostatic model omits both effects. Use measured thrust, back EMF and thermal data from [commissioning](ELECTRONICS.md) before extrapolating to speed or duty cycle.

## Firmware in the loop

The [digital twin](https://maci0.github.io/openlm-twin/) runs the axis and powered winder firmware against simulated coils, carriage, encoder, stepper drivers and cam switch. Its force table stays within 0.2% of the one above over the design travel. The alignment sequence was tuned on it because the earlier 1 V version rarely freed a carriage held by rail friction. The table counts accepted alignments from 16 starting positions and four moving masses (0.2, 0.3, 0.5 and 0.8 kg).

| Rail friction | Reference | Compact |
|---|---|---|
| up to 0.5 N | 64 of 64 | 64 of 64 |
| 0.75 N | 63 of 64 | 64 of 64 |
| 1.0 N | 61 of 64 | 61 of 64 |
| 1.5 N | 50 of 64 | 42 of 64 |
| 2.0 N | 0 of 64 | 0 of 64 |

A rejected alignment switches the bridge off and prints the reason. Within these runs the carriage moved at most 28.5 mm from its start and the supply delivered at most 0.23 A. Friction, mass, inductance and drag are assumed, so measure the drag of your own carriage first.

## Magnetic flux density and field lines

[Reference field map](simulation/magnetic-field.png) · [Numerical field grid](simulation/magnetic-field.csv.gz) · [Excitation and mesh metadata](simulation/magnetic-field.json)

The three panels show the fixed magnets, six energized coil packs, and their vector sum. The first panel spans the whole shaft. The other two zoom in on the mover. Orange outlines show copper cross-sections. Color is field magnitude in tesla and arrows follow the field direction. Each panel has its own scale; the winding contribution is much weaker than the magnet field in the bore. White gaps mark masked regions. Use the CSV for quantitative comparisons because the plot saturates at each panel's 98th percentile.

The grid is an axial cross-section at y=0, sampled every 1 mm along travel and 0.5 mm across the shaft. At positive transverse coordinate x, the transverse component equals radial B; at negative x the sign reverses. Rotational symmetry supplies the full spatial field in this idealization. Magpylib's analytical finite-cylinder solution supplies the magnet field. Each coil is represented by a 6 × 6 grid of circular current filaments, weighted by turns, winding direction, phase and series wiring. Coil-interior self-fields and ambiguous magnet boundary samples are masked. Fields in the air gap and outside the motor remain available. Relative permeability is taken as unity outside the ideal magnets. The steel guide rail, connectors, eddy currents and dynamic driver response are excluded from this map.

The solver checks on-axis magnet flux against a separate end-face formula and checks coil-field refinement from 6 × 6 to 12 × 12 at two witness points. The reported difference measures convergence at those points only. A calibrated three-axis Hall probe scanned at a known standoff across two pole pairs would test field direction, spatial period and magnitude. Record the probe active-element offset and repeat with bus off and known phase currents.

The default operating point is x=0, 1 A phase peak, electrical angle 0°, giving A/B/C currents of +1/−0.5/−0.5 A. Angle is the phase-A current reference. For a field map at another operating point, use a generated dimensions.json and pick a new output directory:

```sh
.venv/bin/python simulation/field.py builds/reference/dimensions.json builds/field-at-25mm --position-mm 25 --peak-a 1 --angle-deg 90
```

Set `--peak-a 0` for an unpowered axis. The independent field command computes a static excitation snapshot; the thrust simulation sweeps commutation with position.

In the reference map, at shaft center and 7.5 mm from the axis, the magnet-only transverse field is −0.566 T. The energized coils add −0.0078 T transverse and −0.0181 T axial at that point. At the two refinement witnesses, increasing from 36 to 144 filaments per coil changes the winding field by at most 4.0 µT. These are computed spatial samples, and their signs refer to the plotted coordinate axes.

Use [Hall-probe scan instructions](electronics/CALIBRATION.md) and [the field comparison tool](simulation/compare_field.py) to compare an unpowered shaft with the field model at measured probe positions.
