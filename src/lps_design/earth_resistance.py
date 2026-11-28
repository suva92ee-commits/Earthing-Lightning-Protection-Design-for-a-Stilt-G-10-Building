"""Earth-electrode resistance formulas (homogeneous soil).

References: IS 3043 (Code of practice for earthing), IEEE Std 80 / Sunde, Dwight (1936).
All lengths in metres, resistivity in ohm-metre, results in ohm.
"""
import math
from typing import Iterable


def rod_resistance(rho: float, length: float, diameter: float) -> float:
    """Single vertical rod / pipe (Dwight):  R = rho/(2*pi*L) * (ln(8L/d) - 1)."""
    return rho / (2 * math.pi * length) * (math.log(8 * length / diameter) - 1)


def plate_resistance(rho: float, area: float) -> float:
    """Plate (disc-equivalent):  R = rho/(4 r),  r = sqrt(A/pi)."""
    r = math.sqrt(area / math.pi)
    return rho / (4 * r)


def ring_resistance(rho: float, ring_diameter: float, conductor_diameter: float, depth: float) -> float:
    """Buried ring conductor (Sunde):
        R = rho/(2*pi^2*D) * [ ln(8D/d) + ln(4D/h) ]
    D = equivalent ring diameter, d = equivalent conductor diameter, h = burial depth.
    """
    d = ring_diameter
    return rho / (2 * math.pi ** 2 * d) * (
        math.log(8 * d / conductor_diameter) + math.log(4 * d / depth)
    )


def equivalent_diameter_of_strip(width: float, thickness: float) -> float:
    """Equivalent round-conductor diameter of a flat strip ~ perimeter/pi ~ (width+thickness)*2/pi."""
    return 2 * (width + thickness) / math.pi


def equivalent_ring_diameter(length: float, width: float) -> float:
    """Diameter of the circle with the same area as a rectangular ring."""
    return 2 * math.sqrt(length * width / math.pi)


def foundation_resistance(rho: float, raft_area: float) -> float:
    """Raft/foundation rebar mat treated as an equivalent disc (conservative: ignores burial depth)."""
    return plate_resistance(rho, raft_area)


def rods_in_parallel(r_single: float, n: int, utilisation: float) -> float:
    """n identical rods spaced >= 2L apart.  R_group = R / (n * eta)."""
    return r_single / (n * utilisation)


def parallel(resistances: Iterable[float]) -> float:
    return 1.0 / sum(1.0 / r for r in resistances)


def min_pits_for_target(r_single: float, utilisation: float, others: Iterable[float], target: float, n_max: int = 100) -> int:
    """Smallest number of identical pits so that (pits || others) <= target."""
    others = list(others)
    for n in range(1, n_max + 1):
        group = rods_in_parallel(r_single, n, utilisation)
        if parallel([group] + others) <= target:
            return n
    raise ValueError("Target not reachable with n_max pits")
