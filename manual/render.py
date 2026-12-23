"""Build a standalone manual using the current axis geometry and assembly instructions."""

import csv
import html
import json
import re
from pathlib import Path

import cadquery as cq
from cadquery.occ_impl.exporters.svg import getSVG

from mechanical.powered import PRINTS


def illustrations(root):
    axis = cq.Assembly.load(str(root / "mechanical/axis.step"))
    winder = cq.Assembly.load(str(root / "mechanical/winder.step"))

    def drawing(assembly, select, direction):
        parts = [
            s.moved(loc) for s, name, loc, _ in assembly if select(name.split("/")[-1])
        ]
        shape = cq.Compound.makeCompound(parts)
        svg = getSVG(
            shape,
            {
                "width": 680,
                "height": 260,
                "marginLeft": 24,
                "marginTop": 18,
                "showAxes": False,
                "showHidden": False,
                "projectionDir": direction,
                "strokeColor": (27, 48, 49),
            },
        )
        svg = (
            svg[svg.index("<svg") :]
            .replace('width="680.0"', 'viewBox="0 0 680 260" width="100%"')
            .replace('height="260.0"', 'height="100%"')
        )
        return re.sub(r"(-?\d+\.\d{3})\d+", r"\1", svg)

    views = {}
    for key, prefixes in {
        "axis": ("end_", "rail", "block", "carriage", "shaft-sleeve", "coil_"),
        "carriage": ("carriage",),
        "support": ("end_0",),
        "coil": ("coil_1",),
        "stack": ("coil_",),
        "rail": ("rail", "block", "carriage"),
    }.items():
        views[key] = drawing(
            axis, lambda n, prefixes=prefixes: n.startswith(prefixes), (0.52, -1, 0.64)
        )
    for key, parts in {
        "winder": None,
        "stand": {"front"},
        "crank": {"crank"},
        "cassette": {"front_cheek", "core", "rear_cheek"},
        "core": {"core"},
    }.items():
        views[key] = drawing(
            winder,
            lambda n, parts=parts: parts is None or n in parts,
            (1.3, -0.64, 0.62),
        )
    powered = cq.Assembly.load(str(root / "mechanical/powered-winder.step"))
    for name, prefix in (
        ("powered", ""),
        ("slide", "wire-slide"),
        ("drive", "motor-foot-0"),
        ("supportRods", "rod-support-0"),
        ("switchFoot", "switch-foot"),
    ):
        views[name] = drawing(
            powered, lambda n, p=prefix: n.startswith(p), (1.3, -0.64, 0.62)
        )
    return views


def inline(text):
    text = html.escape(text)
    text = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r'<a href="\2">\1</a>', text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
    return re.sub(r"`([^`]+)`", r"<code>\1</code>", text)


def section(text, title):
    pattern = r"^## " + re.escape(title) + r"\n(.*?)(?=^## |\Z)"
    return re.search(pattern, text, re.MULTILINE | re.DOTALL).group(1).strip()


def blocks(text):
    rendered = []
    for group in text.split("\n\n"):
        lines = group.splitlines()
        if group.startswith("```"):
            rendered.append(
                "<pre><code>" + html.escape("\n".join(lines[1:-1])) + "</code></pre>"
            )
        elif group.startswith("#"):
            if group.startswith("## "):
                rendered.append("<h3>" + inline(group[3:]) + "</h3>")
        elif group.startswith("|"):
            table = []
            for i, line in enumerate(lines):
                if i == 1:
                    continue
                tag = "th" if i == 0 else "td"
                cells = "".join(
                    f"<{tag}>{inline(c.strip())}</{tag}>"
                    for c in line.strip("|").split("|")
                )
                table.append("<tr>" + cells + "</tr>")
            rendered.append(
                '<div class="tablewrap"><table>' + "".join(table) + "</table></div>"
            )
        elif re.match(r"\d+\. ", group):
            items = [re.sub(r"^\d+\. ", "", l) for l in lines if l]
            rendered.append(
                "<ol>" + "".join(f"<li>{inline(i)}</li>" for i in items) + "</ol>"
            )
        else:
            rendered.extend("<p>" + inline(l) + "</p>" for l in lines if l)
    return "".join(rendered)


def parts_list(root):
    printed = {
        "tube-end": 2,
        "carriage": 1,
        "scale-tower": 2,
        **PRINTS,
        "winder-crank": 1,
        "indicator-clamp": 1,
    }
    files = sorted((root / "mechanical/stl").glob("*.stl"))
    if {p.stem for p in files} != printed.keys():
        raise ValueError("Printable parts and manual quantities disagree")
    items = ["<h3>Print files</h3><ul>"]
    for p in files:
        route = ' class="wind-only"' if p.stem.startswith("winder-") else ""
        if p.stem in PRINTS and p.stem not in (
            "winder-core",
            "winder-stand",
            "winder-cheek",
            "winder-switch-foot",
        ):
            route = ' class="powered-only"'
        elif p.stem == "winder-crank":
            route = ' class="crank-only"'
        items.append(
            f'<li{route}>{printed[p.stem]} × <a href="mechanical/stl/{p.name}" download>{p.name}</a></li>'
        )
    items.append(
        '</ul><p>For local PETG printing, send these STL quantities to <a href="https://www.starzstech.com/3d-printing">Starz Stationz in Singapore</a>. For a shaft magnet quote, send the dimensions and quantity below to <a href="https://www.sgmagnetics.com/">SG Magnetics</a>.</p><p><a href="BOM.csv" download>Download the purchasing CSV</a>. Match the dimensions and quantity before ordering. Marketplace links open searches for the specified part.</p>'
    )
    with (root / "BOM.csv").open(newline="") as f:
        group = None
        for row in csv.DictReader(f):
            route_class = {
                "Winder only": "wind-only",
                "Purchased coils only": "order-only",
                "Hand crank only": "crank-only",
                "Powered winder only": "powered-only",
            }.get(row["Group"], "")
            if row["Group"] != group:
                group = row["Group"]
                items.append(f'<h3 class="{route_class}">{html.escape(group)}</h3>')
            links = []
            for field, caption in [
                ("Supplier product or configurator", "Supplier"),
                ("AliExpress search (verify variant)", "AliExpress search"),
            ]:
                if row[field]:
                    links.append(f'<a href="{html.escape(row[field])}">{caption}</a>')
            items.append(
                f'<p class="{route_class}"><strong>'
                + html.escape(row["Buy quantity"] + " · " + row["Part"])
                + "</strong><br>"
                + html.escape(row["Required variant or size"])
                + "<br>"
                + " · ".join(links)
                + "</p>"
            )
    return "".join(items)


def render(root, d):
    assembly = (root / "ASSEMBLY.md").read_text()
    electronics = (root / "ELECTRONICS.md").read_text()

    def numbered(doc, title, first, last, start=1):
        sec = section(doc, title)
        parts = re.split(r"^\d+\. ", sec, flags=re.MULTILINE)[1:]
        rendered = []
        for number, part in enumerate(parts[first - 1 : last], start):
            text, _, rest = part.strip().partition("\n\n")
            rendered.append(f'<ol start="{number}"><li>{inline(text)}</li></ol>')
            rendered.append(blocks(rest))
        return "".join(rendered)

    winder = "Assemble the winding apparatus"
    coils = "Wind and connect six identical coils"
    shaft = "Assemble the shaft and guide"
    flash = "Flash and test"
    details = [
        blocks(section(assembly, "Print and check fit")),
        numbered(assembly, winder, 1, 2),
        numbered(assembly, winder, 3, 5) + numbered(electronics, flash, 1, 1, start=4),
        numbered(assembly, coils, 1, 2),
        numbered(assembly, coils, 3, 5),
        numbered(assembly, shaft, 1, 2),
        numbered(assembly, shaft, 3, 5),
        numbered(assembly, shaft, 6, 6),
        blocks(section(electronics, "Harness"))
        + blocks(section(electronics, "Driver sourcing")),
        numbered(electronics, flash, 2, 2),
        numbered(electronics, flash, 3, 4),
    ]
    config = {"dimensions": d, "views": illustrations(root), "details": details}
    outer = d["bore_mm"] + 2 * d["radial"]
    (
        root / "coil-order.txt"
    ).write_text(f"""OpenLM | Prototype winding quotation | {d["travel_mm"]:g} mm travel

Please quote six identical round self-supporting air-core coils, supplied loose.
Quote one first article and five more after sample approval (six total).
Delivery destination: Singapore. Please quote in SGD if possible, or identify the currency.
Please itemise tooling, the sample, the remaining five, delivery and any GST included. State minimum order and lead times.

Per finished coil, after bonding and cure
  Turns                 {d["turns"]} exactly, one continuous winding
  Wire                  Round enamelled copper, 0.33–0.335 mm bare, 0.375 mm maximum over insulation and bond coat
  Clear inside diameter {d["bore_mm"]:g} mm target, +0.15 / -0.00 mm
  Outside diameter      {outer:.2f} mm nominal, propose tolerance within ±0.40 mm including bond material
  Axial width           {d["width"]:.2f} mm nominal, propose tolerance within ±0.10 mm
  Construction          Self-bonding wire or electrically insulating impregnation. Remove winding tooling after cure.
  Leads                 Two insulated flying tails, at least 100 mm free each, labelled S (start) and F (finish).
                        Route both tails outward, keeping the bore and stacking faces clear.
  Winding sense         Mark one axial face with a dot. Viewed from the dotted face, following the wire from S
                        toward F runs counterclockwise around the bore. Use the same marking on every coil.
  DC resistance         Approximately {d["coil_r"]:.2f} ohms per winding near room temperature before lead allowance.
                        Measure all units at the same temperature and report temperature, test points and resistance.
                        Request (max - min) / mean resistance within 5% for the set.

Please confirm attainable tolerances and any deviations before manufacture. Provide a winding-direction sketch,
wire and bonding-system specifications and a first-article inspection showing ID, maximum OD, width and resistance.
The buyer will check that the sample clears a 13 mm OD tube and fits the {outer + 1.15:.2f} mm cradle before accepting the batch.
""")
    template = Path(__file__).with_name("guide.template.html").read_text()
    calibration = (
        (root / "electronics/CALIBRATION.md")
        .read_text()
        .replace("](../mechanical/", "](mechanical/")
    )
    template = template.replace("<!--PARTS-->", parts_list(root)).replace(
        "<!--CALIBRATION-->", blocks(calibration)
    )
    guide = (root / "POWERED-WINDER.md").read_text()
    config["poweredDetails"] = [
        blocks(section(guide, title))
        for title in (
            "Print the winding fixture",
            "Assemble the drive and traverse",
            "Wire and check direction",
            "Dry run and wind",
        )
    ]
    fit = section(assembly, "Print and check fit").split("\n\n")
    config["fitCheck"] = blocks(fit[-1])
    config["coilCheck"] = numbered(assembly, coils, 2, 2)
    config["purchasedDetails"] = blocks(section(assembly, "Using purchased coils"))
    (root / "assembly.html").write_text(
        template.replace(
            "/*MANUAL_DATA*/null",
            json.dumps(config, separators=(",", ":")).replace("<", "\\u003c"),
        )
    )
