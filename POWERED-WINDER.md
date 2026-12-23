# Build the powered coil winder

One motor turns the removable cassette. A second motor drives a wire guide along the spindle. The XIAO checks the cam switch once per revolution, reverses the guide at each layer and stops at the turn count for the selected profile. You load the wire, set the start position, inspect each layer, apply the bonding system and remove the cured coil. Build one coil at a time.

## Print the winding fixture

[Download the complete STL print kit](mechanical/winder-print-kit.zip) · [Illustrated print sheet](mechanical/winder-print-sheet.png) · [Assembled fixture in STEP](mechanical/powered-winder.step)

| Qty | Print file | Purpose |
|---|---|---|
| 2 | [Bearing stand](mechanical/stl/winder-stand.stl) | Supports the M8 spindle on 608 bearings |
| 2 | [Cassette cheek](mechanical/stl/winder-cheek.stl) | Forms the sides of the coil |
| 1 | [Winding core](mechanical/stl/winder-core.stl) | Sets this profile's coil bore |
| 2 | [Motor foot](mechanical/stl/winder-motor-foot.stl) | Holds the two NEMA 17 motors |
| 2 | [Rod support](mechanical/stl/winder-rod-support.stl) | Holds the guide rods parallel to the spindle |
| 1 | [Wire slide](mechanical/stl/winder-wire-slide.stl) | Carries the M5 nut and PTFE feed tube |
| 1 | [Index cam](mechanical/stl/winder-index-cam.stl) | Trips the turn switch once per shaft revolution |
| 1 | [Switch foot](mechanical/stl/winder-switch-foot.stl) | Holds the roller switch at an adjustable distance from the cam |

Print the 12 pieces in the supplied orientation in PETG, 0.2 mm layers, four walls and at least 35% infill. Print one slide and rod support first. The rods must slide freely through the carriage while staying fixed in the end supports. Clear stringing and ream the slide bores together if needed. The 2 mm OD PTFE tube passes through the upper cross-hole. The lower hex pocket fits a standard M5 nut. Reuse the stands, cheeks and switch foot from a manual winder. Use the core generated for this axis. Remove the crank and its grip for powered operation.

## Assemble the drive and traverse

Use a flat 260 × 180 × 12 mm or larger board. In the STEP, Y is along the shafts, X is across them and Z is height above the board. Center the cassette at X=0, Y=0. Allow at least 155 mm of board toward the motors, 90 mm beyond the cassette toward the cam and 55 mm outside the spindle on the switch side. Align with rods in place, transfer foot holes and through-bolt. Fit feet or spacers under the board to clear nuts.

| Station | X (mm) | Y (mm) | Height or alignment |
|---|---:|---:|---|
| Spindle bearing stands | 0 | −37.5, +37.5 | Spindle center 59 mm |
| Motor feet | 0, +62 | −105 | 5 mm motor shafts point toward +Y |
| Traverse rod supports | +62 | −36, +36 | Screw at Z=59 mm, rods at X=50 and 74 mm |
| Cam and switch | 0, about −31 | Cam starts +64, switch foot near +69 | Adjust roller to the actual switch |

1. Fit the bearings and spindle. Cut and deburr the M8 rod to 160 mm, placing its ends near Y=−83 and +77. Clamp the two release-film-lined cheeks and core at center with M8 nuts and washers. Leave 6.25 mm between cheeks. Set spindle end float with spacers against the bearing inner races and lock the adjusting nuts. Trap the cam between nuts outside the positive-Y bearing. Hand-rotate to check clearance.
2. Fit each motor behind its foot using four M3 screws. Select screw length for the 6 mm plate and the motor manufacturer's permitted thread depth. Couple the first shaft to the M8 spindle with a 5-to-8 mm clamp coupler. Match motor and spindle centerlines before tightening. Leave a small gap between shaft ends inside each coupler.
3. Trap a standard M5 × 0.8 hex nut in the slide's hex pocket. Retain its outer face with a dab of epoxy, keeping adhesive out of the threads. Run two straight Ø6 × 90 mm smooth rods through the slide and both supports. Secure the rods in the supports only. Pass a straight M5 × 0.8 × 130 mm screw through the center clearances and the slide nut. Couple to motor two with a 5-to-5 mm clamp coupler. Set axial play using washers and pairs of thin M5 jam nuts either side of the far support. The screw must rotate freely without perceptible end float. Align the rods before tightening the feet. Check at least 8 mm of free carriage motion.
4. Fit a smooth PTFE tube, 1 mm ID × 2 mm OD, about 65 mm long, through the slide along X at Z=70 mm. Point the polished outlet toward the cassette. Its tip sits about 22 mm from the spindle centerline and outside the 19 mm cheek radius. Retain it with tape at the inlet. Feed wire from a freely turning reel through lightly loaded felt pads and the tube. Confirm the outlet clears both cheeks throughout travel.
5. Transfer the roller switch's two body holes onto the switch foot. Position it so the high side of the cam closes COM–NO once per revolution without bottoming the lever. Adjust using the foot slots. Mark a spindle starting position with the switch open and closure near the middle of the next turn. Fit a clear guard over the exposed rotating shaft and couplers. Keep tails tied inside the cassette envelope.

## Wire and check direction

Power off when connecting motors or changing their wiring. Use two A4988 carriers and the XIAO ESP32S3 that later runs the axis. Connect one harness at a time: keep the axis driver and encoder off the board while it winds. XIAO power comes from USB. Use a separate current-limited 12 V supply for the motors, a 2 A inline fuse and a latching two-pole normally closed stop switch rated for the DC load. Put one pole in series with the motor supply positive and the other in the stop-sense circuit. Test the switch before fitting wire.

| From | To |
|---|---|
| D0 / D1 | Spindle driver STEP / DIR |
| D3 / D4 | Traverse driver STEP / DIR |
| D8 | Both active-low ENABLE inputs, with 10 kΩ pull-up to 3V3 |
| D5 | Stop-sense pole, other contact GND (closed to run) |
| D10 | Roller switch NO, COM to GND |
| XIAO 3V3 / GND | Both carriers VDD / logic GND. Join supply negative to common ground |
| Both carriers | Tie RESET and SLEEP to 3V3. Tie MS1, MS2 and MS3 to GND for full steps |
| Switched 12 V / negative | Both carriers VMOT / power GND. Fit 100 µF ≥25 V across each VMOT/GND beside the board |
| Motor coils | Identify the two winding pairs with a meter. One pair per driver 1A/1B, the other per 2A/2B |

Follow the carrier's current-limit procedure for its actual sense resistance. Start at 0.4 A current limit per carrier for the unloaded test. On the Pololu A4988, VREF = 8 × sense resistance × current limit. Set it before testing, inspect for missed steps and check motor and driver temperature. [Driver pinout and adjustment](https://www.pololu.com/product/1182)

Install [PlatformIO Core](https://docs.platformio.org/en/latest/core/installation/index.html). From this build's electronics directory run `pio run -e powered_winder -t upload` and `pio device monitor -b 115200`. Send `?` to see the index and stop-loop states. The mode number is 0 idle, 1 running, 2 layer pause or 3 finished. While the stop loop is open, `t`, `g` and `n` are ignored. Turn the unpowered shaft by hand to verify a single interval of closure each revolution. Press the hardware stop. Require motor power to drop and stopOpen=1. Release the stop. Motion requires a new command. The firmware starts disabled after reset.

## Dry run and wind

1. With motor power off, place the guide at the starting cheek. Put the center of its outlet 0.31 mm inboard of the inner face (the two endpoints are 5.625 mm apart). Position the cam at its open start mark. First run without wire. Close the guard, apply motor power, send `t` and observe the first revolution. If the slide heads toward the cheek, or the spindle turns against the winding direction in step 3, use the hardware stop. Power down and reverse one motor winding pair on the affected motor. Reset both start positions.
2. At 16 verified turns the guide should be at the far edge. Check travel with an indicator parallel to Y, targeting 5.625 ±0.10 mm. Send `n` for the return layer. At 32 turns the guide should return to its starting position within 0.10 mm. Verify shaft witness marks, both reversals and the stop switch with an unloaded fixture. Resolve binding, backlash, loose couplers or index mismatches before loading copper. The switch verifies shaft rotations. The guide has open-loop positioning.
3. Release with `!`, isolate motor power and reset the guide and cam manually. Line the cassette with release film, check the finished bore against the profile and leave a labelled 100 mm S lead through the cheek slit. Load 0.33 mm bare enamelled wire with finished diameter at most 0.375 mm. Route the wire tangentially. Viewed from the face marked for slot 6, the deposited wire must run counterclockwise from S toward F. Feed with light felt tension. Restore power and send `g`. The fixture advances the guide at 0.375 mm per turn over 15 pitches and holds the edge for the crossover turn. Watch that the turns actually lie alongside each other.
4. The drive holds at every 16-turn layer. Inspect the lay and use the chosen wire bonding system. Apply the specified thin coat of electrical epoxy with an applicator while motion is paused. Keep hands and loose leads clear, then send `n` for the next layer. The drive stops at the profile target, which may fall partway through a layer. After “Done”, secure the finish tail, send `!` and isolate motor power. Leave a 100 mm F lead and cure. Draw out the spindle to free the cassette, following step 2 under “Wind and connect six identical coils” in the [assembly notes](ASSEMBLY.md), and measure the coil before winding the other five.
5. `!` aborts and releases both motors. The physical stop also cuts motor power. A missing or extra index pulse aborts at the next whole-turn check. A stop, reset or power loss invalidates the guide reference. Secure the wire, inspect the lay and start the powered program from a fresh empty cassette and the two start marks. The firmware has no mid-coil recovery.
