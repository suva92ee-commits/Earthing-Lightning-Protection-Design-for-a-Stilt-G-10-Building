"""Soil resistivity from Wenner 4-pin test:  rho = 2*pi*a*R  (valid for a >> probe depth)."""
import math
from statistics import mean
from typing import Iterable, List, Tuple


def wenner_rho(a_m: float, r_ohm: float) -> float:
    return 2 * math.pi * a_m * r_ohm


def apparent_resistivities(readings: Iterable[Tuple[float, float]]) -> List[Tuple[float, float, float]]:
    """Return [(a, R, rho)] for each reading."""
    return [(a, r, wenner_rho(a, r)) for a, r in readings]


def design_resistivity(readings: Iterable[Tuple[float, float]], seasonal_factor: float) -> float:
    """Average apparent resistivity x seasonal correction factor."""
    rhos = [wenner_rho(a, r) for a, r in readings]
    return mean(rhos) * seasonal_factor
