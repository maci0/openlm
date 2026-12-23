"""One dimensional specification shared by the CAD, BOM, firmware and models."""

import math
from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class Design:
    travel_mm: float = 150
    rail_mm: float = 300
    magnet_length_mm: float = 20
    bore_mm: float = 14.25
    axis_height_mm: float = 42
    turns: int = 249

    def dimensions(self):
        for name, value in asdict(self).items():
            if type(value) not in (int, float) or not math.isfinite(value):
                raise ValueError(f"{name} must be a finite number")
        if not (40 <= self.travel_mm <= 500 and 100 <= self.rail_mm <= 700):
            raise ValueError(
                "Supported horizontal travel is 40–500 mm and rail length 100–700 mm"
            )
        if not (
            19 <= self.magnet_length_mm <= 22
            and 14 <= self.bore_mm <= 15
            and 40 <= self.axis_height_mm <= 52
        ):
            raise ValueError(
                "Use 19–22 mm magnet length, 14–15 mm coil bore, 40–52 mm shaft height"
            )
        if type(self.turns) is not int or not 200 <= self.turns <= 256:
            raise ValueError("Specify an integer 200–256 turns per coil")
        pitch = self.magnet_length_mm * 0.34
        width = 6.25
        pack = 5 * pitch + width
        count = 2 * math.ceil(
            (self.travel_mm + pack + 2 * self.magnet_length_mm)
            / (2 * self.magnet_length_mm)
        )
        stack = count * self.magnet_length_mm
        # The first alignment can move the carriage 30 mm either way.
        if self.rail_mm < max(self.travel_mm, 60) + 48 + 10:
            raise ValueError(
                "Rail must clear the 48 mm carriage, a 5 mm stop margin at both ends and at least 60 mm of movement"
            )
        radial = math.ceil(self.turns / 16) * 0.375
        length = math.pi * (self.bore_mm + radial) * self.turns / 1000
        # Conservative simply-supported aluminium sleeve, ignoring bonded magnet stiffness.
        span = (stack + 22) / 1000
        area_magnet = math.pi * 0.012**2 / 4
        area_sleeve = math.pi * (0.013**2 - 0.0121**2) / 4
        inertia = math.pi * (0.013**4 - 0.0121**4) / 64
        sag = (
            1000
            * 5
            * 9.81
            * (7500 * area_magnet + 2700 * area_sleeve)
            * span**4
            / (384 * 69e9 * inertia)
        )
        if sag + 0.25 >= (self.bore_mm - 13) / 2:
            raise ValueError(
                f"Predicted shaft sag {sag:.2f} mm consumes alignment clearance"
            )
        return dict(
            asdict(self),
            sag=sag,
            pitch=pitch,
            width=width,
            pack=pack,
            count=count,
            stack=stack,
            tube=stack + 36,
            support_spacing=stack + 22,
            period=2 * self.magnet_length_mm,
            radial=radial,
            wire_m=length,
            coil_r=3.22 * length / (math.pi * 20.25 * 249 / 1000),
            base=max(self.rail_mm, stack + 36) + 50,
        )
