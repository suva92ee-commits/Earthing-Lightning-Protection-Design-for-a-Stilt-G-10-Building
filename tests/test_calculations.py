import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from lps_design import conductor_sizing as cs, earth_resistance as er, risk_assessment as ra, soil_resistivity as sr


def test_collection_area_hand_calc():
    # L=20, W=15, H=37 -> 300 + 2*111*35 + pi*111^2
    expected = 300 + 2 * 111 * 35 + math.pi * 111 ** 2
    assert math.isclose(ra.collection_area(20, 15, 37), expected, rel_tol=1e-12)


def test_lpl_selection_boundaries():
    assert ra.select_lpl(0.99) == "I+"
    assert ra.select_lpl(0.96) == "I"
    assert ra.select_lpl(0.93) == "II"
    assert ra.select_lpl(0.85) == "III"
    assert ra.select_lpl(0.50) == "IV"
    assert ra.select_lpl(-0.1) is None


def test_wenner():
    assert math.isclose(sr.wenner_rho(2.0, 7.6), 2 * math.pi * 2.0 * 7.6)


def test_rod_resistance_known_value():
    # 100 ohm-m, 3 m x 50 mm pipe -> ~27.4 ohm (Dwight)
    r = er.rod_resistance(100, 3.0, 0.050)
    assert 27.0 < r < 28.0


def test_more_rods_lower_resistance():
    r = er.rod_resistance(100, 3.0, 0.05)
    assert er.rods_in_parallel(r, 8, 0.8) < er.rods_in_parallel(r, 4, 0.8) < r


def test_parallel():
    assert math.isclose(er.parallel([2.0, 2.0]), 1.0)


def test_min_pits_meets_target():
    r = er.rod_resistance(114.8, 3.0, 0.05)
    n = er.min_pits_for_target(r, 0.75, [3.5, 2.8], 1.0)
    group = er.rods_in_parallel(r, n, 0.75)
    assert er.parallel([group, 3.5, 2.8]) <= 1.0
    if n > 1:
        g2 = er.rods_in_parallel(r, n - 1, 0.75)
        assert er.parallel([g2, 3.5, 2.8]) > 1.0


def test_fault_current_and_strip():
    i = cs.fault_current_ka(1000, 5, 415)
    assert math.isclose(i, 27.82, rel_tol=1e-2)
    s = cs.min_area_mm2(i, 1.0, 80)
    assert cs.select_strip(s, [(25, 3), (50, 6), (50, 8)]) == (50, 8)


def test_down_conductors():
    assert cs.number_of_down_conductors(70, 10) == 7
    assert cs.number_of_down_conductors(5, 10) == 2
