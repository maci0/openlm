# What the published ratings imply about the windings

## WD TL-7230

A six-coil candidate uses **176 turns per coil of 0.46 mm bare copper**, with two coils in series per phase. Its estimated resistance is **2.41 Ω** and its force constant is **4.44 N per peak phase amp**. Its balanced inductance is **599 µH**, substantially below WD's **932 µH** catalog value. This candidate is useful for understanding the likely scale of the winding. It fails the inductance check as a replica.

| Quantity | Catalog | Six-coil candidate, peak-current interpretation | Three-coil candidate, RMS-current interpretation |
|---|---:|---:|---:|
| Turns per coil | Undisclosed | 176 | 241 |
| Bare copper diameter | Undisclosed | 0.46 mm | 0.38 mm |
| Active winding length | Undisclosed | 40 mm | 20 mm |
| Estimated coil OD | Undisclosed | 27.58 mm | 27.77 mm |
| Phase resistance at 25 °C | 2.30 Ω | 2.407 Ω | 2.407 Ω |
| Force per amp in the column's current convention | 4.34 N/A | 4.437 N/A | 4.374 N/A |
| Average balanced-phase inductance | 932 µH listed as phase inductance | 599 µH | 657 µH |

The model assumes a 12 mm magnet stack inside the specified 13 mm shaft, axial N42 cylinders of length 10 mm, 1.30 T remanence, 14 mm coil bore, maximum 28 mm winding OD and a series-star winding. Those internal dimensions and materials are hypotheses. It tries 3–18 coils in multiples of three, four pitches (1, 2, 4 or 5 sixths of the 20 mm electrical period), integer turns and wire diameters from 0.24 to 0.65 mm in 0.01 mm increments. It reserves 0.25 mm between packs and adds 0.025 mm to wire diameter for enamel. It excludes combinations beyond the 72 mm mover length. Lead resistance, steel backing, conductive-housing effects and winding deformation are omitted. [WD catalog and ratings](https://www.wd-drive.com/en/products/tubular-linear/)

For each winding, resistance follows copper resistivity times the sum of the actual turn circumferences divided by bare wire area. Thrust comes from integrating the radial field's spatial fundamental through each annular turn and summing balanced phase currents. Inductance comes from the coaxial circular-loop mutual inductance formula and the round-wire self-inductance approximation, including opposite-polarity turns in the three-phase energy calculation. Candidates first have to match resistance and force within 5%; the table shows the smallest worst relative discrepancy in each current convention. Every retained candidate misses the listed inductance by at least 29%. A direct line-to-line LCR reading, with the third terminal open, would establish a more useful comparison once the wiring and meter frequency are recorded. [Runnable search](simulation/infer_winding.py) · [Retained candidates](simulation/winding-candidates.csv)

There is an independent cross-check using flux linkage. For sinusoidal commutation with peak phase current, Kf = 1.5 × (2π / electrical period) × peak phase flux linkage. WD's 4.34 N/A and 20 mm period imply **9.21 mWb**. Its listed **5.32 mWb** would instead give **2.51 N/A** under those same definitions. The ratio is close to √3, which motivates checking the manufacturer's phase, line and transform conventions. The electronic data sheet provides another clue: if raw values 9698 and 4570 represent µWb and mN/A respectively, the same equation gives **4.570 N/A** from **9.698 mWb**. This agreement supports that interpretation of the defaults, while the catalog and a particular unit can use different values. [WD identification objects](https://www.wd-drive.com/en/docs/reference/object-dictionary/manufacturer-3xxx/)

## LightMake L4

The 110 N crossbeam claim implies **55 N per end** under equal sharing by two motors. If the two motors deliver that force at **3 A peak phase current each**, each would need **18.3 N/A**. The reported 3 A comes from a separate stall-temperature experiment; the current for the 110 N test is unknown. The required constant would instead be **9.17 N/A at 6 A**, or **6.11 N/A at 9 A** per motor. Those alternatives illustrate the sensitivity to the missing measurement. [Crossbeam interview](https://app.myzaker.com/news/article.php?pk=6ad709078e9f0927d4760cca) · [LightMake stall test](https://lightmake.tech/blogs/news/linear-motor-stability-testing)

A simple three-phase tooth-coil estimate gives Kf ≈ 3 × N × B₁ × ℓ × kw, with one concentrated coil per phase, two active sides per turn, peak fundamental gap field B₁, active conductor length ℓ per side, and winding factor kw. Taking **165 turns** as a hypothesis from the winding-station display, **0.8 T** and **kw = 0.9** gives required active lengths of **51.4, 25.7 or 17.1 mm** at those respective currents. A measurement of the lamination stack depth and a simultaneous current/force reading would discriminate among these cases. The displayed count, gap field, winding factor and equality of the gantry motors are assumptions in this calculation. [Winding-station footage](https://www.youtube.com/watch?v=stc_mAbYoZw&t=489s)

For the DIY axis, keep the winding specified by its own profile. The reference profile's 249 turns use a different electrical period and optical feedback system.
