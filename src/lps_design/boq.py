"""Bill of Quantities. Quantities are derived from the design; RATES ARE ASSUMED placeholders (INR).

Replace the rates with your current Schedule of Rates / vendor quotations.
"""
import math
from dataclasses import dataclass
from typing import List

from .config import Building, EarthingDesign


@dataclass
class BoqItem:
    code: str
    description: str
    unit: str
    qty: float
    rate: float          # ASSUMED, INR per unit, supply + install

    @property
    def amount(self) -> float:
        return self.qty * self.rate


def build_boq(b: Building, e: EarthingDesign, n_down_conductors: int, n_air_rods: int,
              n_floor_dbs: int, mesh_m: float, n_rebar_ring_levels: int = 3) -> List[BoqItem]:
    n_cross_y = math.ceil(b.length_m / mesh_m) - 1               # conductors running along Y
    n_cross_x = math.ceil(b.width_m / mesh_m) - 1                # conductors running along X
    roof_mesh = b.perimeter_m + n_cross_y * b.width_m + n_cross_x * b.length_m
    ring_len = 2 * ((b.length_m + 2 * e.ring_offset_m) + (b.width_m + 2 * e.ring_offset_m))
    return [
        BoqItem("A1", "Air terminal rod, 16 mm dia GI, 1.0 m high, with base plate", "Nos", n_air_rods, 1500),
        BoqItem("A2", "GI tape 25x3 mm - roof mesh (perimeter + mesh cross conductors)", "m", round(roof_mesh, 1), 120),
        BoqItem("A3", "GI tape 25x3 mm - bonding of lift machine room, OHT, railings (allowance)", "m", 60, 120),
        BoqItem("D1", "GI tape 25x3 mm - roof ring to column-rebar connection (3 m each)", "m", 3 * n_down_conductors, 120),
        BoqItem("D2", "GI tape 25x3 mm - rebar bonding at intermediate ring levels (1 m each)",
                "m", n_rebar_ring_levels * n_down_conductors, 120),
        BoqItem("D3", "Test link / inspection joint at +1.5 m with SS bolts", "Nos", n_down_conductors, 800),
        BoqItem("E1", "GI strip 50x8 mm - ring earth electrode, buried 0.8 m", "m", round(ring_len, 1), 520),
        BoqItem("E2", "GI strip 25x6 mm - pit-to-ring connections (3 m avg each)", "m", 3 * e.n_pits, 220),
        BoqItem("E3", "Earth pit: GI pipe 50 mm dia x 3 m, backfill compound, chamber & cover", "Nos", e.n_pits, 14000),
        BoqItem("E4", "Main earth bus bar (MEBB) GI 50x8, wall mounted with isolators", "Nos", 1, 6000),
        BoqItem("E5", "GI strip 50x8 mm - MEBB to equipment (assumed route length)", "m", 40, 520),
        BoqItem("S1", "SPD Type 1+2 at main LT panel", "Nos", 1, 35000),
        BoqItem("S2", "SPD Type 2 at floor distribution boards", "Nos", n_floor_dbs, 4500),
        BoqItem("T1", "Earth-resistance testing & commissioning report", "LS", 1, 10000),
    ]


def total(items: List[BoqItem]) -> float:
    return sum(i.amount for i in items)
