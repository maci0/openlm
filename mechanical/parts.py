"""Printable parts in mm. X is axis travel. All bodies start at the print bed."""

import cadquery as cq
import trimesh

from mechanical.powered import fixture


def box(x, y, h, z=0):
    return (
        cq.Workplane("XY")
        .box(x, y, h, centered=(True, True, False))
        .translate((0, 0, z))
    )


def axial(d, length, z):
    return (
        cq.Workplane("YZ")
        .circle(d / 2)
        .extrude(length / 2, both=True)
        .translate((0, 0, z))
    )


def holes(part, xy, d):
    for x, y in xy:
        part = part.cut(cq.Workplane("XY").center(x, y).circle(d / 2).extrude(70))
    return part


def generate(d, out):
    assembly_parts = {}

    def export(name, part):
        dest = out / (name + ".stl")
        assembly_parts[name] = part
        assert len(part.solids().vals()) == 1 and part.val().isValid()
        cq.exporters.export(part, str(dest), tolerance=0.04)
        mesh = trimesh.load_mesh(dest)
        assert mesh.is_watertight and mesh.volume > 0

    # End mount bridges the rail at the mounting stations; feet register on the base.
    end = (
        box(14, 56, 8).union(box(14, 26, d["axis_height_mm"] + 12)).cut(box(16, 16, 10))
    )
    end = end.cut(axial(13.35, 20, d["axis_height_mm"]))
    export("tube-end", holes(end, [(0, -22), (0, 22)], 4.5))
    # Carriage saddle and side pad for bolted optical reader.
    pad = box(48, 65, 4).translate((0, 11, 0))
    saddle = pad.union(box(38, 31, d["axis_height_mm"] - 13)).cut(
        axial(d["bore_mm"] + 2 * d["radial"] + 1.15, 42, d["axis_height_mm"] - 13)
    )
    for x in [-14, 14]:
        saddle = saddle.cut(box(3.5, 33, 2.5, 9).translate((x, 0, 0)))
    # Tool access to carriage screws from above.
    for x in [-10, 10]:
        for y in [-10, 10]:
            saddle = saddle.cut(
                cq.Workplane("XY")
                .center(x, y)
                .circle(3.2)
                .extrude(40)
                .translate((0, 0, 4))
            )
    # EM1 mounts on the outboard face, pins down, M2.5 through bolts.
    saddle = saddle.union(box(30, 4, 23).translate((0, 25, 0)))
    for x in (-10.48, 10.48):
        saddle = saddle.cut(
            cq.Workplane("XZ")
            .center(x, 18)
            .circle(1.4)
            .extrude(3, both=True)
            .translate((0, 25, 0))
        )
    # The cable connector hangs 16 mm below the EM1 holes, through the 4 mm pad.
    saddle = saddle.cut(box(18, 20, 6, -1).translate((0, 39, 0)))
    export(
        "carriage", holes(saddle, [(x, y) for x in [-10, 10] for y in [-10, 10]], 3.4)
    )

    # Winding cassette stacks on M8 spindle. Start-lead notch to edge.
    def disk(d, h, bore):
        return cq.Workplane("XY").circle(d / 2).circle(bore / 2).extrude(h)

    cheek = disk(38, 3, 8.4).cut(box(20, 1.2, 3).translate((10, 0, 0)))
    export("winder-cheek", cheek)
    export("winder-core", disk(d["bore_mm"] - 0.1, d["width"], 8.4))
    stand = (
        box(50, 32, 7)
        .union(box(32, 12, 72))
        .cut(cq.Workplane("XZ").center(0, 59).circle(11.1).extrude(8, both=True))
    )
    export(
        "winder-stand",
        holes(stand, [(x, y) for x in [-19, 19] for y in [-10, 10]], 4.5),
    )
    crank = box(58, 16, 8).union(disk(22, 8, 8.4).translate((-23, 0, 0)))
    export("winder-crank", holes(holes(crank, [(-23, 0)], 8.4), [(23, 0)], 5.4))

    # Two free-standing strip clamps. Transfer the foot holes after setting the gap.
    tower = box(22, 28, 5).union(box(12, 6, 50))
    export("scale-tower", holes(tower, [(0, -10), (0, 10)], 4.5))

    # Mount an 8 mm indicator stem parallel to X at the height of the carriage pad edge.
    clamp = box(40, 26, 4).union(box(16, 22, 28))
    clamp = clamp.cut(axial(8.2, 20, 15)).cut(box(18, 1.4, 14, 15))
    pinch = cq.Workplane("XZ").center(0, 23).circle(1.7).extrude(14, both=True)
    export("indicator-clamp", holes(clamp.cut(pinch), [(-15, 0), (15, 0)], 4.5))

    # Save an assembled STEP reference in global coordinates (rail centerline is X).
    assembly = cq.Assembly()

    def place(name, part, x, y, z):
        assembly.add(part, name=name, loc=cq.Location(cq.Vector(x, y, z)))

    for i, sign in enumerate((-1, 1)):
        place(
            f"end_{i}",
            assembly_parts["tube-end"],
            sign * d["support_spacing"] / 2,
            0,
            0,
        )
    place("carriage", assembly_parts["carriage"], 0, 0, 13)
    place("rail-envelope", box(d["rail_mm"], 12, 8), 0, 0, 0)
    place("block-envelope", box(45.4, 27, 5), 0, 0, 8)
    h = d["axis_height_mm"]
    tube = axial(13, d["tube"], h).cut(axial(12.1, d["tube"] + 2, h))
    place("shaft-sleeve", tube, 0, 0, 0)
    for i in range(d["count"]):
        place(
            f"magnet_{i}",
            axial(12, d["magnet_length_mm"], h),
            (i - (d["count"] - 1) / 2) * d["magnet_length_mm"],
            0,
            0,
        )
    for i in range(6):
        coil = axial(d["bore_mm"] + 2 * d["radial"], d["width"], h).cut(
            axial(d["bore_mm"], 8, h)
        )
        place(f"coil_{i + 1}", coil, (i - 2.5) * d["pitch"], 0, 0)
    assembly.export(str(out.parent / "axis.step"))
    # Orient the crank spindle along Y. A spaced-out cassette shows assembly order.
    winder = cq.Assembly()
    for label, y in [("front", -37.5), ("rear", 37.5)]:
        winder.add(
            assembly_parts["winder-stand"],
            name=label,
            loc=cq.Location(cq.Vector(0, y, 0)),
        )
    rotate = cq.Vector(1, 0, 0)
    for label, key, y in [
        ("crank", "winder-crank", -64),
        ("front_cheek", "winder-cheek", -6.125),
        ("core", "winder-core", -3.125),
        ("rear_cheek", "winder-cheek", 3.125),
    ]:
        part = assembly_parts[key]
        if key == "winder-crank":
            part = part.translate((23, 0, 0))
        winder.add(part, name=label, loc=cq.Location(cq.Vector(0, y, 59), rotate, -90))
    winder.add(
        cq.Workplane("XZ").center(0, 59).circle(4).extrude(100, both=True),
        name="M8-spindle-envelope",
    )
    winder.export(str(out.parent / "winder.step"))

    fixture(assembly_parts, export, box, holes, out)
