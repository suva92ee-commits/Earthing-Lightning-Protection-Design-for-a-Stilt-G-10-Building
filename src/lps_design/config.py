"""Single source of truth for all project inputs.

Every number that is an ASSUMPTION is marked 'ASSUMED' so it is easy to
find and replace with real site / client data.
"""
from dataclasses import dataclass
from typing import List, Tuple


@dataclass(frozen=True)
class Building:
    length_m: float = 20.0            # plan length (X direction)
    width_m: float = 15.0             # plan width  (Y direction)
    stilt_height_m: float = 3.0       # stilt (parking) floor
    typical_floor_height_m: float = 3.0
    habitable_floors: int = 11        # G + 10
    parapet_m: float = 1.0
    machine_room_height_m: float = 3.0
    grid_x_m: Tuple[float, ...] = (0.0, 5.0, 10.0, 15.0, 20.0)
    grid_y_m: Tuple[float, ...] = (0.0, 7.5, 15.0)

    @property
    def roof_level_m(self) -> float:
        return self.stilt_height_m + self.habitable_floors * self.typical_floor_height_m

    @property
    def height_m(self) -> float:
        """Height used for collection area = roof level + parapet."""
        return self.roof_level_m + self.parapet_m

    @property
    def perimeter_m(self) -> float:
        return 2 * (self.length_m + self.width_m)


@dataclass(frozen=True)
class Site:
    # ASSUMED: ground flash density (flashes / km^2 / year). Replace with
    # local lightning-density data.
    ground_flash_density: float = 5.0
    # IEC 62305-2 location factor Cd: 0.5 = surrounded by objects of same height (urban)
    location_factor_cd: float = 0.5
    # Wenner 4-pin readings: (spacing a [m], measured resistance R [ohm])
    # ASSUMED sample data - REPLACE with actual field measurements.
    wenner_readings: Tuple[Tuple[float, float], ...] = (
        (1.0, 15.9), (2.0, 7.6), (4.0, 3.6), (8.0, 1.75), (16.0, 0.85),
    )
    # ASSUMED seasonal correction (measure in monsoon -> design for dry season)
    seasonal_factor: float = 1.25


@dataclass(frozen=True)
class Structure:
    construction: str = "RC"          # "RC" | "steel" | "masonry"
    roof_type: str = "common"         # "metal" | "common" | "flammable"
    c3_contents: float = 1.0          # standard-value contents
    c4_occupancy: float = 1.0         # normally occupied
    c5_consequence: float = 1.0       # continuity of services not critical


@dataclass(frozen=True)
class EarthingDesign:
    # Lightning ring electrode (Type B)
    ring_offset_m: float = 1.0            # distance from building face
    ring_depth_m: float = 0.8
    ring_strip_width_m: float = 0.050     # 50 x 8 GI strip
    ring_strip_thk_m: float = 0.008
    raft_extension_m: float = 0.5         # raft projects beyond building
    # Earth pits (GI pipe electrodes)
    pit_pipe_length_m: float = 3.0
    pit_pipe_dia_m: float = 0.050
    n_electrical_pits: int = 8
    n_lightning_pits: int = 8
    pit_utilisation: float = 0.75         # ASSUMED group utilisation factor
    pit_line_offset_m: float = 3.5        # pits sit on a line this far from the building
    # Targets
    target_lightning_ohm: float = 10.0
    target_electrical_ohm: float = 1.0
    # Fault level (for earth-conductor sizing)
    transformer_kva: float = 1000.0
    transformer_z_percent: float = 5.0     # ASSUMED
    lv_voltage_v: float = 415.0
    fault_duration_s: float = 1.0          # conservative
    k_gi: float = 80.0                     # ASSUMED design constants - verify vs IS 3043 / IEC 60364-5-54
    k_cu: float = 159.0

    @property
    def n_pits(self) -> int:
        return self.n_electrical_pits + self.n_lightning_pits


BUILDING = Building()
SITE = Site()
STRUCTURE = Structure()
EARTHING = EarthingDesign()

# Standard GI strip sizes (width mm, thickness mm)
GI_STRIPS: List[Tuple[int, int]] = [
    (25, 3), (25, 6), (32, 6), (40, 6), (50, 6), (50, 8), (65, 8), (75, 8), (75, 10), (100, 10),
]
# Standard Cu strip sizes (width mm, thickness mm)
CU_STRIPS: List[Tuple[int, int]] = [(25, 3), (25, 5), (40, 5), (50, 5), (50, 6), (75, 6)]
