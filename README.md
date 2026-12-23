<h1>
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/logo-dark.svg">
    <img src="docs/logo-light.svg" alt="OpenLM single-axis bench build" width="360">
  </picture>
</h1>

**[Open the interactive assembly manual](https://maci0.github.io/openlm/)**. Offline, open `assembly.html` from a copy of this repository. Choose a step, inspect the part views, and check it off as you build. The manual opens on **Powered winder**. Print the [12-piece winding fixture](mechanical/winder-print-sheet.png) and follow the [winder setup and dry run](POWERED-WINDER.md). **Hand winder** and **Purchased coils** remain available.

Build one horizontal, ironless tubular linear motor with six moving coils wound on a printed fixture, a fixed magnet shaft, an MGN12H rail and a Seeed XIAO ESP32S3. The central 150 mm is the design travel. The supplied firmware exercises a local ±5 mm window for commissioning. Its first powered test uses 12 V and an unloaded carriage.

1. [Buy parts by quantity and variant](SHOPPING.md) or import the [CSV](BOM.csv). Buy the optical reader and its matching strip together.
2. [Build the powered winder](https://maci0.github.io/openlm/), [wind by hand](https://maci0.github.io/openlm/?coils=wind) or [request six finished coils](coil-order.txt). The printable parts include the axis mounts, the winding fixture with a powered or hand-cranked spindle, and a calibration indicator clamp.
3. [Wire, flash and measure](ELECTRONICS.md). Choose an assembled driver or the included JLCPCB fabrication package.
4. [Run the digital twin](https://maci0.github.io/openlm-twin/) to try the axis and winder firmware in a browser before you wire anything.
5. [Inspect the design calculations](SIMULATION.md), [commercial hardware evidence](RESEARCH.md) and [video index](VIDEO-INDEX.md).

**Build status.** This revision has executable magnetic, thermal and motion models, geometry-checked STLs and axis, hand counter and powered winder firmware targets. It awaits a physical first article. The critical first measurements are coil diameter and resistance, end-to-end clearance, encoder counts, thrust per amp and temperature rise. Commercial printer speeds and precision are separate benchmarks.

[Generate a different size](GENERATOR.md) · [Reference profile](profiles/reference.json) · [Compact profile](profiles/compact.json)

[View the magnetic field](simulation/magnetic-field.png) · [Download its numerical grid](simulation/magnetic-field.csv.gz) · [Motor assembly STEP](mechanical/axis.step) · [Powered winder STEP](mechanical/powered-winder.step) · [Hand winder STEP](mechanical/winder.step)

To compute a new excitation on the supplied reference geometry, create `.venv` as described in [GENERATOR.md](GENERATOR.md) and run:

```sh
.venv/bin/python simulation/field.py mechanical/reference-dimensions.json builds/field-25mm --position-mm 25 --peak-a 1 --angle-deg 90
```

[Calibration tooling, gauges and commands](electronics/CALIBRATION.md)

## License

[CC BY-NC 4.0](LICENSE). You may build, share and change OpenLM for non-commercial purposes if you credit it, link to this repository and say what you changed.

The winding dimensions and phase sequence follow [cmore839’s experimental motor](https://github.com/cmore839/DIY-Linear-Motor/tree/daec83e02bc872bd109a5852742364d5467c7fc6), also CC BY-NC 4.0. The XIAO electronics, printed fixtures and analysis here adapt that architecture. The SimpleFOCMini PCB files in `electronics/jlcpcb` keep their [MIT license](electronics/jlcpcb/LICENSE.txt).
