# Generate an axis and winder

The default manual route is Powered winder. Each profile exports its own core, print sheet, powered assembly STEP and firmware turn target.

Use Python 3.12. From the project directory:

```sh
python3.12 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python generate.py profiles/reference.json builds/reference
.venv/bin/python generate.py profiles/compact.json builds/compact
```

Copy either JSON profile and edit it. Each invocation writes a fresh directory. Open assembly.html in a browser for the illustrated, dimension-matched instructions. BUILD.md contains the cut list, and the STEP assemblies open in a CAD viewer. Import the millimetre STLs into a slicer. The package includes dimension-matched winding tooling, a cut list, procurement CSV, simulation plots and data, and firmware with the matching electrical period.

| Input | Unit | What changes |
|---|---|---|
| travel_mm | mm | Working interval, number of magnet pairs, cut lengths, shaft deflection check and simulated travel |
| rail_mm | mm | MGN12H rail and screw count, base length, assembly envelope and strip length. At least travel_mm + 58 mm, and never below 118 mm so the first alignment has room |
| magnet_length_mm | mm | Magnet SKU, electrical period, winding pitch and spacers, pole count, model and commutation |
| bore_mm | mm | Coil clearance, removable winding core, winding length, resistance and cradle |
| axis_height_mm | mm | End-mount and carriage heights relative to the 13 mm rail/block assembly |
| turns | integer | Copper length, layer count, radial build, cradle, predicted thrust, resistance and copper heating |

The family uses 12 mm axial magnets, 13 mm tubing, MGN12H, six coils, 0.33 mm wire, and a 150 LPI readhead. Maintaining these interfaces lets the same driver PCB and encoder mount serve every variant. Buy magnets in an actual vendor length before selecting the profile. The compact profile deliberately exercises different dimensions; availability of its nonstandard 22 mm magnet length needs supplier confirmation. The shaft calculation treats the aluminium sleeve as a simply supported beam and ignores adhesive stiffening. A 0.25 mm alignment allowance is reserved after estimated sag. Check actual straightness, base flatness and winding eccentricity on every build. For longer spans the generator may reject a requested travel despite adequate rail length.

The reference is a 150 mm axis with a 300 mm rail and 40 mm electrical period. The compact example is 90 mm on a 200 mm rail with a 44 mm period. Print the winder core supplied for the same profile as the carriage.

Every generated build includes the magnetic field map, compressed signed field components, excitation metadata and a standalone field solver. Change `--position-mm`, `--peak-a` or `--angle-deg` to evaluate another operating point. See [simulation instructions](SIMULATION.md).

Each generated folder includes coil-order.txt with the purchasing dimensions and winding specification for that profile. In assembly.html, choose Powered winder, Hand winder or Purchased coils.
