"""Lightning risk assessment (simplified approach based on IEC 62305-2 / IS/IEC 62305-2).

Method
------
1. Collection area         Ad  = L*W + 2*(3H)*(L+W) + pi*(3H)^2          [m^2]
2. Dangerous events/year   Nd  = Ng * Ad * Cd * 1e-6
3. Tolerable frequency     Nc  = 5.5e-3 / C,   C = C2*C3*C4*C5
4. Required efficiency     E   = 1 - Nc/Nd  -> select Lightning Protection Level (LPL)

NOTE: coefficient tables are the commonly used simplified-method values.
Verify them against the edition of the standard you cite before using the
result in a formal submission.
"""
import math
from dataclasses import dataclass
from typing import Optional

# C2: structural coefficient  {construction: (metal roof, common roof, flammable roof)}
C2_TABLE = {
    "steel": (0.5, 1.0, 2.0),
    "RC": (1.0, 1.0, 2.5),
    "masonry": (1.0, 1.5, 2.5),
}
_ROOF_INDEX = {"metal": 0, "common": 1, "flammable": 2}

# LPL parameters (IEC 62305-1 / -3): efficiency, rolling-sphere radius R [m],
# mesh size [m], typical down-conductor spacing [m]
LPL_TABLE = {
    "I":   {"efficiency": 0.98, "sphere_r": 20, "mesh": 5,  "dc_spacing": 10},
    "II":  {"efficiency": 0.95, "sphere_r": 30, "mesh": 10, "dc_spacing": 10},
    "III": {"efficiency": 0.90, "sphere_r": 45, "mesh": 15, "dc_spacing": 15},
    "IV":  {"efficiency": 0.80, "sphere_r": 60, "mesh": 20, "dc_spacing": 20},
}


def collection_area(length: float, width: float, height: float) -> float:
    """Equivalent collection area of an isolated structure (m^2)."""
    return length * width + 2 * (3 * height) * (length + width) + math.pi * (3 * height) ** 2


def dangerous_events(ng: float, ad: float, cd: float) -> float:
    """Expected direct strikes per year to the structure."""
    return ng * ad * cd * 1e-6


def c_factor(construction: str, roof_type: str, c3: float, c4: float, c5: float) -> float:
    c2 = C2_TABLE[construction][_ROOF_INDEX[roof_type]]
    return c2 * c3 * c4 * c5


def tolerable_frequency(c: float) -> float:
    return 5.5e-3 / c


def required_efficiency(nd: float, nc: float) -> float:
    return 1.0 - nc / nd


def select_lpl(efficiency: float) -> Optional[str]:
    """Map required efficiency E to a protection level.

    Returns 'I+' (LPL I plus extra measures), 'I'..'IV', or None (LPS optional).
    """
    if efficiency > 0.98:
        return "I+"
    if efficiency > 0.95:
        return "I"
    if efficiency > 0.90:
        return "II"
    if efficiency > 0.80:
        return "III"
    if efficiency > 0.0:
        return "IV"
    return None


@dataclass
class RiskResult:
    ad_m2: float
    nd: float
    c: float
    nc: float
    efficiency: float
    lpl: Optional[str]


def assess(length, width, height, ng, cd, construction, roof_type, c3, c4, c5) -> RiskResult:
    ad = collection_area(length, width, height)
    nd = dangerous_events(ng, ad, cd)
    c = c_factor(construction, roof_type, c3, c4, c5)
    nc = tolerable_frequency(c)
    e = required_efficiency(nd, nc)
    return RiskResult(ad, nd, c, nc, e, select_lpl(e))
