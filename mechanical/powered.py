"""Powered winding fixture. Spindle and traverse run along Y in the assembly."""

from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

import cadquery as cq
import numpy as np
import trimesh
from matplotlib import pyplot as plt
from matplotlib.collections import PolyCollection

# Printed quantities for one powered fixture (all STLs are oriented for printing).
PRINTS = {
    "winder-stand": 2,
    "winder-cheek": 2,
    "winder-core": 1,
    "winder-motor-foot": 2,
    "winder-rod-support": 2,
    "winder-wire-slide": 1,
    "winder-index-cam": 1,
    "winder-switch-foot": 1,
}


def fixture(parts, export, box, holes, out: Path):
    def ybore(x, z, diameter, length):
        return (
            cq.Workplane("XZ")
            .center(x, z)
            .circle(diameter / 2)
            .extrude(length / 2, both=True)
        )

    motor = box(61, 30, 6).union(box(52, 6, 83))
    motor = motor.cut(ybore(0, 59, 23, 10))
    for x in (-15.5, 15.5):
        for z in (43.5, 74.5):
            motor = motor.cut(ybore(x, z, 3.5, 10))
    export(
        "winder-motor-foot",
        holes(motor, [(x, y) for x in (-25, 25) for y in (-10, 10)], 4.5),
    )

    # Foot holes leave room for an M4 washer beside the 38 mm post.
    support = box(61, 20, 6).union(box(38, 8, 67))
    for x in (-12, 12):
        support = support.cut(ybore(x, 59, 6.2, 12))
    support = support.cut(ybore(0, 59, 6, 12))
    export("winder-rod-support", holes(support, [(-25, 0), (25, 0)], 4.5))

    slide = box(37, 15, 22)
    for x in (-12, 12):
        slide = slide.cut(ybore(x, 7, 6.35, 20))
    pocket = (
        cq.Workplane("XZ")
        .center(0, 7)
        .polygon(6, 8.25 / np.cos(np.pi / 6))
        .extrude(4.5)
    )
    slide = slide.cut(pocket.translate((0, -3, 0))).cut(ybore(0, 7, 5.8, 20))
    eye = cq.Workplane("YZ").center(0, 18).circle(1.1).extrude(25, both=True)
    export("winder-wire-slide", slide.cut(eye))

    cam = cq.Workplane("XY").center(2.5, 0).circle(12).extrude(4)
    export("winder-index-cam", cam.cut(cq.Workplane("XY").circle(4.2).extrude(5)))
    switch = box(36, 28, 5).union(box(26, 4, 70))
    for y in (-9, 9):
        switch = switch.cut(cq.Workplane("XY").center(0, y).slot2D(20, 4.5).extrude(6))
    export("winder-switch-foot", switch)

    a = cq.Assembly(name="powered-winder")

    def place(name, part, x, y, z, rotate=0):
        a.add(
            part,
            name=name,
            loc=cq.Location(cq.Vector(x, y, z), cq.Vector(1, 0, 0), rotate),
        )

    for i, y in enumerate((-37.5, 37.5)):
        place(f"stand-{i}", parts["winder-stand"], 0, y, 0)
        place(f"bearing-{i}", ybore(0, 59, 22, 7).cut(ybore(0, 59, 8, 9)), 0, y, 0)
    for name, part, y in (
        ("cheek-1", "cheek", -6.125),
        ("core", "core", -3.125),
        ("cheek-2", "cheek", 3.125),
        ("cam", "index-cam", 64),
    ):
        place(name, parts["winder-" + part], 0, y, 59, -90)
    for i, x in enumerate((0, 62)):
        place(f"motor-foot-{i}", parts["winder-motor-foot"], x, -105, 0)
        place(f"motor-envelope-{i}", box(42, 40, 42), x, -128, 38)
        place(f"motor-shaft-{i}", ybore(0, 59, 5, 22), x, -97, 0)
        place(f"coupler-envelope-{i}", ybore(0, 59, 20, 25), x, -84, 0)
    for i, y in enumerate((-36, 36)):
        place(f"rod-support-{i}", parts["winder-rod-support"], 62, y, 0)
    for i, x in enumerate((50, 74)):
        place(f"smooth-rod-{i}", ybore(0, 59, 6, 90), x, 0, 0)
    place("M5-leadscrew", ybore(0, 59, 5, 130), 62, -18, 0)
    place("M8-spindle", ybore(0, 59, 8, 160), 0, -3, 0)
    place("wire-slide", parts["winder-wire-slide"], 62, 0, 52)
    tube = cq.Workplane("YZ").circle(1).circle(0.5).extrude(65)
    place("PTFE-guide", tube, 22, 0, 70)
    place("switch-foot", parts["winder-switch-foot"], -31, 69, 0)
    a.export(str(out.parent / "powered-winder.step"))
    print_sheet(out)
    with ZipFile(out.parent / "winder-print-kit.zip", "w", ZIP_DEFLATED) as kit:
        kit.write(out.parent / "winder-print-sheet.png", "winder-print-sheet.png")
        kit.writestr(
            "print-quantities.txt",
            "Millimetres. PETG, 0.2 mm layers, four walls, 35% infill. Print in supplied orientation.\n"
            + "".join(f"{qty} x {name}.stl\n" for name, qty in PRINTS.items()),
        )
        for name in PRINTS:
            kit.write(out / (name + ".stl"), name + ".stl")


def print_sheet(out):
    fig, axes = plt.subplots(2, 4, figsize=(12, 6), facecolor="#fafaf5")
    for ax, (name, quantity) in zip(axes.flat, PRINTS.items(), strict=True):
        # Small triangles, so drawing them back to front hides what lies behind.
        solid = trimesh.load_mesh(out / (name + ".stl"))
        vertices, faces = trimesh.remesh.subdivide_to_size(
            solid.vertices, solid.faces, 1.5
        )[:2]
        mesh = trimesh.Trimesh(vertices, faces)
        faces = mesh.triangles
        front = np.array([0.55, -1.0, 0.72])
        front /= np.linalg.norm(front)
        right = np.cross([0, 0, 1], front)
        right /= np.linalg.norm(right)
        up = np.cross(front, right)
        visible = mesh.face_normals @ front > 0
        triangles = faces[visible]
        order = np.argsort(triangles.mean(axis=1) @ front)
        coords = triangles[order] @ np.stack([right, up], axis=1)
        light = np.maximum(0, mesh.face_normals[visible][order] @ [-0.3, -0.35, 0.9])
        colors = (0.50 + 0.46 * light[:, None]) * np.array([0.30, 0.65, 0.59])
        ax.add_collection(
            PolyCollection(
                coords, facecolors=colors, edgecolors="none", antialiaseds=False
            )
        )
        ax.autoscale()
        ax.margins(0.10)
        ax.set_aspect("equal")
        ax.axis("off")
        ax.set_title(f"{quantity} × {name.removeprefix('winder-')}", fontsize=12)
    fig.suptitle("Powered coil winder  /  print one set", fontsize=19)
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    fig.savefig(out.parent / "winder-print-sheet.png", dpi=150)
    plt.close(fig)
