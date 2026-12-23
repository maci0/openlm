# Calibrate one assembled axis

Run these commands in the electronics directory belonging to the **particular generated axis**. Install pyserial with `python -m pip install pyserial==3.5`. Upload the axis firmware with `pio run -e xiao -t upload`. Close PlatformIO's serial monitor before opening the calibration port. Substitute the port reported by `pio device list` and a meaningful physical axis identifier. Every run creates a new JSON file containing raw readings, time, axis ID and fit or failure. Choose a new filename for each run.

## Encoder scale and reversal

For an 8 mm stem, print [indicator-clamp.stl](../mechanical/stl/indicator-clamp.stl) in PETG with four walls and its flat foot on the bed. Deburr the bore, slide the stem through and lightly tighten an M3 × 30 bolt with washer and nut across the top slot. Confirm the indicator spindle still returns freely. The stem axis is 15 mm above the base, centered on the carriage pad's 13–17 mm edge. Place the clamp outboard of the rail, line its spindle up with the pad end face, then transfer the two 4.5 mm mounting holes on 30 mm centers. Use two M4 through-bolts on the rail base or a rigid coplanar extension. A commercial stand on the same base also works. Verify the clamp stays still under probe preload by repeating a reading against a fixed stop. Bring the ball tip onto the end face of the carriage pad with its spindle parallel to travel, preferably near the rail centerline. Keep the mounting arm short and locked. Give the indicator 1–2 mm preload at the zero station with at least 20 mm stroke left. Move the carriage through the entire test by hand once and verify continuous contact. Fix any shifting, tilt or side loading before zeroing. Record gauge model, serial number and calibration date in your bench log. [Reference indicator](https://www.mitutoyo.com/products/small-tool-instruments-and-data-management/indicators/digimatic-indicators/absolute-digimatic-indicator-id-u/)

```sh
python calibrate.py scale /dev/ttyACM0 scale-before.json --axis bench-X
```

Disconnect motor-bus power and keep USB connected. Zero the indicator. Move monotonically through 0, 5, 10, 15 and 20 mm and back through 15, 10, 5 and 0. Enter the actual settled indicator reading at each stop. If you overshoot, restart the pass with a fresh report. The tool takes three encoder readings per stop, fits millimetres per count with a free intercept, and records errors in both directions. For this 150 LPI reader the nominal increment is 0.04233 mm. The first-article gates are a slope within 2% of nominal, peak fitted error ≤0.10 mm, and paired reversal difference ≤0.10 mm. They are commissioning tolerances. Repeat at several locations before accepting one scale factor for the full rail.

If runs agree and the fitted correction exceeds your indicator and fixture uncertainty, apply it to this axis only:

```sh
python calibrate.py apply-scale scale-before.json
pio run -e xiao -t upload
python calibrate.py scale /dev/ttyACM0 scale-after.json --axis bench-X
```

Applying writes the positive scale magnitude into src/encoder_override.h. The measured sign depends on indicator orientation. The phase routine determines commutation direction independently. Check the flashed value in the new report's initial.mm_per_count. Regenerating a new fabrication directory starts it with nominal calibration.

## Commutation alignment

Remove the contact gauge. Center the carriage, disconnect payload, leave at least 30 mm clearance each way and set the supply to 12 V with a 0.3 A bus limit. Keep the physical disconnect within reach. Turn on the bus and run:

```sh
python calibrate.py phase /dev/ttyACM0 phase.json --axis bench-X
```

Typing ARM starts the existing bounded field sweep. The tool records raw counts, modes, signed 4 mm sweep displacement and residual on returning to the start. It disables the bridge on exit. The drive itself requires 3–5 mm measured advance and ≤0.6 mm return error. A rejected sweep retains its trace and the drive's own reason. Repeat from different initial positions and inspect the direction and return scatter. An incremental scale loses its absolute origin on reset, so this alignment still runs on each arming. The phase report measures encoder response during commutation. Use the independent indicator subsequently for small commanded jogs.

## Force constant used by the field model

With the bridge physically disconnected, restrain the carriage with an inline bidirectional force gauge on a rigid base. Align it along travel. At each station take two short measurements with opposite DC currents between A and B and C open. Record the signed actual currents and signed forces with a consistent gauge orientation. Install the force gauge so it can register both signs without taking up slack. De-energize between readings and before repositioning. Check cold resistance and monitor coil temperature throughout.

Use 16 equally spaced positions, beginning in the central region, over one electrical period excluding its repeated endpoint. For the reference motor these are 0, 2.5, …, 37.5 mm. For the compact 44 mm period they are 0, 2.75, …, 41.25 mm. Set each station within 0.1 mm and enter its nominal position as `x_mm`. Use a travel reference covering that distance. The 25.4 mm indicator alone needs a measured gauge-block offset for the second segment. CSV columns are:

```csv
x_mm,i_plus_a,f_plus_n,i_minus_a,f_minus_n
```

From a generated electronics directory run the following command. In the source checkout use ../mechanical/reference-dimensions.json in place of ../dimensions.json.

```sh
python calibrate.py force force-readings.csv ../dimensions.json force-fit.json --axis bench-X
```

The fit divides the force difference by the current difference, then extracts the fundamental over one pole pair. It reports N/A for the two-terminal experiment and multiplies by √3/2 to express balanced peak-phase N/A for comparison with simulation/force.csv. The RMS residual includes spatial harmonics, fixture errors and noise. A poor fit merits repeating the measurements with the load line and station spacing checked. Neither the force fit nor the zero-current field model establishes a continuous thermal rating.

## Validate the simulated magnet field

Use a signed DC gaussmeter with a documented sensitive axis and Hall-element location, a nonmagnetic positioning fixture and enough range for the simulated field at the chosen offset. The PCE-MFM 3000 is a uniaxial reference instrument with a 0–3000 mT DC range; borrowing a calibrated meter is practical for a single build. [Instrument specification](https://www.pce-instruments.com/india/measuring-instruments/test-meters/gauss-meter-tesla-meter-pce-instruments-gauss-meter-pce-mfm-3000-det_6161631.htm)

Disconnect all motor power. Remove the forcer or park it clear of the scan. Clamp the shaft with its magnetic-stack midpoint at axial zero. Mark the positive travel direction. Fix the probe in a nonmagnetic block with its sensitive axis pointing radially outward and move it along the shaft using a slide. Zero it away from magnets according to its manual. Record the **Hall element's distance from the shaft center**, including probe packaging. Choose an accessible offset, for example 15 mm if the probe body clears the shaft. Keep steel fixtures away. At 17 evenly spaced stations covering one complete electrical period, let the display settle and record signed mT. Record gauge ID, orientation, temperature and standoff uncertainty in the bench log.

CSV headers: `axial_mm,transverse_mm,B_transverse_mT`. From a generated electronics directory run:

```sh
python ../simulation/compare_field.py ../dimensions.json hall-scan.csv hall-fit.json --axis bench-X
```

Use the simulation Python environment. In the source checkout, use ../mechanical/reference-dimensions.json for the dimensions argument to the scan command. The tool evaluates the same finite-cylinder field at each measured location. For the signed comparison, orient the pinned, slot-1 end of the shaft toward negative axial coordinates as shown in the assembly manual. The raw RMS error compares the unadjusted prediction to the gauge. A fitted amplitude ratio, constant bias and second RMS value help distinguish systematic scale error from shape error. A negative ratio suggests reversed polarity or probe direction. Standoff, probe tilt, neighboring steel and magnet strength can all change amplitude, so a fitted ratio alone cannot establish magnet grade. This scan tests the permanent-magnet contribution only.
