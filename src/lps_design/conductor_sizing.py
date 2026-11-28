"""Conductor sizing: fault-current based earth conductor, down-conductor count, strip selection."""
import math
from typing import List, Optional, Tuple


def fault_current_ka(kva: float, z_percent: float, voltage_v: float) -> float:
    """3-phase fault current at transformer LV terminals (infinite source), kA."""
    return kva / (math.sqrt(3) * voltage_v * z_percent / 100.0)


def min_area_mm2(fault_ka: float, duration_s: float, k: float) -> float:
    """Adiabatic equation  S = I*sqrt(t)/k."""
    return fault_ka * 1000.0 * math.sqrt(duration_s) / k


def select_strip(required_mm2: float, strips: List[Tuple[int, int]]) -> Optional[Tuple[int, int]]:
    """First standard strip with area >= required."""
    for w, t in strips:
        if w * t >= required_mm2:
            return (w, t)
    return None


def number_of_down_conductors(perimeter_m: float, spacing_m: float, minimum: int = 2) -> int:
    return max(minimum, math.ceil(perimeter_m / spacing_m))
