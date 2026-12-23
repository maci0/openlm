import csv
import unittest

from axis_design import Design


class GeometryTests(unittest.TestCase):
    def test_reference(self):
        d = Design().dimensions()
        self.assertEqual((d["tube"], d["count"], d["period"]), (276, 12, 40))
        self.assertAlmostEqual(d["pack"], 40.25)

    def test_custom_pitch(self):
        d = Design(
            travel_mm=90, rail_mm=200, magnet_length_mm=22, turns=224
        ).dimensions()
        self.assertEqual(d["period"], 44)
        self.assertGreaterEqual(d["stack"], 90 + d["pack"] + 44)
        self.assertAlmostEqual(d["radial"], 5.25)

    def test_bad_inputs(self):
        for args in (
            {"travel_mm": 200, "rail_mm": 200},
            {"travel_mm": 40, "rail_mm": 110},
            {"bore_mm": 13},
            {"turns": 249.5},
            {"axis_height_mm": float("nan")},
            {"travel_mm": 500, "rail_mm": 650, "bore_mm": 14},
        ):
            with self.subTest(args=args), self.assertRaises(ValueError):
                Design(**args).dimensions()  # ty: ignore[invalid-argument-type] - malformed profile input

    def test_reference_manual_matches_fabrication_files(self):
        import json
        from pathlib import Path

        root = Path(__file__).resolve().parent
        page = (root / "assembly.html").read_text()
        data, _ = json.JSONDecoder().raw_decode(page.split("const data=", 1)[1])
        dimensions = json.loads(
            (root / "mechanical/reference-dimensions.json").read_text()
        )
        self.assertEqual(data["dimensions"], dimensions)
        specification = (root / "coil-order.txt").read_text()
        self.assertIn(f"{dimensions['turns']} exactly", specification)
        self.assertIn(f"{dimensions['bore_mm']:g} mm target", specification)
        self.assertIn("counterclockwise", specification)
        self.assertIn('href="coil-order.txt"', page)
        self.assertIn('href="?coils=wind"', page)
        self.assertIn(str(dimensions["turns"]) + " turns", data["details"][3])
        self.assertIn("F6 to F3", data["details"][4])
        for file in (root / "mechanical/stl").glob("*.stl"):
            self.assertIn(f'href="mechanical/stl/{file.name}" download', page)
        with (root / "BOM.csv").open(newline="") as f:
            from html import escape

            for row in csv.DictReader(f):
                self.assertIn(escape(row["Buy quantity"] + " · " + row["Part"]), page)
        self.assertTrue(all("<path" in view for view in data["views"].values()))

    def test_reference_parts_list_is_the_published_one(self):
        from pathlib import Path

        from generate import parts_list

        with (Path(__file__).resolve().parent / "BOM.csv").open(newline="") as f:
            published = list(csv.DictReader(f))
        self.assertEqual(parts_list(Design().dimensions()), published)

    def test_calibration_files_stay_with_their_axis(self):
        from generate import ROOT, without_local_files

        names = ["scale-before.json", "force-readings.csv", "calibrate.py", ".pio"]
        self.assertEqual(
            without_local_files(str(ROOT / "electronics"), names),
            {"scale-before.json", "force-readings.csv", ".pio"},
        )
        self.assertEqual(
            without_local_files(str(ROOT / "electronics/jlcpcb"), ["bom.csv"]), set()
        )

    def test_generated_package_follows_its_profile(self):
        import json
        from pathlib import Path
        from tempfile import TemporaryDirectory

        import cadquery as cq
        import trimesh

        from generate import make

        # Values chosen so one inserted dimension contains another original one.
        config = {
            "travel_mm": 90,
            "rail_mm": 300,
            "magnet_length_mm": 20.4,
            "bore_mm": 14.34,
            "axis_height_mm": 44,
            "turns": 224,
        }
        with TemporaryDirectory() as temp:
            profile = Path(temp) / "profile.json"
            profile.write_text(json.dumps(config))
            out = Path(temp) / "out"
            make(profile, out)
            d = json.loads((out / "dimensions.json").read_text())
            self.assertTrue((out / "LICENSE").is_file())
            assembly = (out / "ASSEMBLY.md").read_text()
            for text in (
                f"deburr a {d['tube']:g} mm tube",
                "Target diameter 14.34 mm",
                f"**{d['pitch']:g} mm center spacing**",
                "**224 turns**, typically 14 full layers of 16.",
                "44 mm above the base",
            ):
                self.assertIn(text, assembly)
            self.assertIn(
                "windingTurns = 224;",
                (out / "electronics/src/geometry.h").read_text(),
            )
            stl = out / "mechanical/stl"
            core = trimesh.load_mesh(stl / "winder-core.stl").extents
            self.assertAlmostEqual(core[0], 14.24, delta=0.02)
            self.assertAlmostEqual(core[2], 6.25, delta=0.001)
            end = trimesh.load_mesh(stl / "tube-end.stl").extents
            self.assertAlmostEqual(end[2], 56, delta=0.001)
            # TE 3-640440-5 on the EM1's pins, detector side outward: 8.08 mm from the
            # wall and 2.79 mm below the bolts, which sit 18 mm above the pad's underside.
            axis = cq.Assembly.load(str(out / "mechanical/axis.step"))
            carriage = next(
                s.moved(loc) for s, name, loc, _ in axis if name.endswith("carriage")
            )
            connector = (
                cq.Workplane("XY")
                .box(12.7, 6.99, 13.21, centered=(True, True, False))
                .translate((0, 27 + 8.08, 13 + 18 - 2.79 - 13.21))
            )
            clash = connector.intersect(cq.Workplane(carriage))
            self.assertEqual(clash.solids().size(), 0)
            winder = {
                name.split("/")[-1]: s.moved(loc).BoundingBox()
                for s, name, loc, _ in cq.Assembly.load(
                    str(out / "mechanical/winder.step")
                )
            }
            self.assertLess(winder["crank"].ymax + 1, winder["front"].ymin)
            # K = turns * mean circumference * field: independent of the force code.
            rows = list(csv.reader((out / "simulation/force.csv").open()))[1:]
            center = min(rows, key=lambda r: abs(float(r[0])))
            self.assertAlmostEqual(float(center[1]), 9.0, delta=0.9)

    def test_published_manual_links_resolve(self):
        import re
        from pathlib import Path
        from tempfile import TemporaryDirectory

        from manual.pages import REPOSITORY, build

        root = Path(__file__).resolve().parent
        with TemporaryDirectory() as temp:
            out = Path(temp) / "site"
            build(out)
            page = (out / "index.html").read_text()
            links = set(re.findall(r'(?:href|src)=\\?"([^"\\]+)', page))
            local = {l for l in links if not l.startswith(("https://", "?", "#"))}
            self.assertIn("mechanical/winder-print-kit.zip", local)
            for link in local:
                self.assertTrue((out / link).is_file(), link)
            source = {
                l.removeprefix(REPOSITORY) for l in links if l.startswith(REPOSITORY)
            }
            self.assertIn("ELECTRONICS.md", source)
            for link in source:
                self.assertTrue((root / link).exists(), link)

    def test_powered_winder_print_kit(self):
        from pathlib import Path
        from zipfile import ZipFile

        from mechanical.powered import PRINTS

        root = Path(__file__).resolve().parent
        self.assertEqual(sum(PRINTS.values()), 12)
        with ZipFile(root / "mechanical/winder-print-kit.zip") as kit:
            self.assertEqual(
                {name for name in kit.namelist() if name.endswith(".stl")},
                {name + ".stl" for name in PRINTS},
            )
            for name, quantity in PRINTS.items():
                self.assertIn(
                    f"{quantity} x {name}.stl",
                    kit.read("print-quantities.txt").decode(),
                )
                self.assertEqual(
                    kit.read(name + ".stl"),
                    (root / "mechanical/stl" / (name + ".stl")).read_bytes(),
                )
