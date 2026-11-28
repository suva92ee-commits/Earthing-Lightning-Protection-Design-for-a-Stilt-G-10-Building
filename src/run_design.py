"""Run the full design calculation and write results/design_summary.{json,md}.

Usage:  python src/run_design.py
"""
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from lps_design import boq, conductor_sizing as cs, earth_resistance as er, risk_assessment as ra, soil_resistivity as sr
from lps_design.config import BUILDING as B, CU_STRIPS, EARTHING as E, GI_STRIPS, SITE as S, STRUCTURE as ST

OUT = Path(__file__).resolve().parents[1] / "results"


def run():
    # ---- 1. Risk assessment --------------------------------------------------
    risk = ra.assess(B.length_m, B.width_m, B.height_m, S.ground_flash_density, S.location_factor_cd,
                     ST.construction, ST.roof_type, ST.c3_contents, ST.c4_occupancy, ST.c5_consequence)
    lpl = risk.lpl if risk.lpl not in (None, "I+") else ("I" if risk.lpl == "I+" else None)
    p = ra.LPL_TABLE[lpl]

    # ---- 2. LPS geometry -----------------------------------------------------
    n_dc_min = cs.number_of_down_conductors(B.perimeter_m, p["dc_spacing"])
    n_dc = 8                                           # symmetric layout: 4 corners + 4 mid-points
    max_dc_spacing = max(B.length_m / 2, B.width_m / 2)
    side_flash_height = max(0.0, B.height_m - p["sphere_r"])
    mesh_x = B.length_m / math.ceil(B.length_m / p["mesh"])
    mesh_y = B.width_m / math.ceil(B.width_m / p["mesh"])
    ng_sens = []
    for ng_s in (2, 3, 5, 7, 10):
        rk = ra.assess(B.length_m, B.width_m, B.height_m, ng_s, S.location_factor_cd, ST.construction,
                       ST.roof_type, ST.c3_contents, ST.c4_occupancy, ST.c5_consequence)
        ng_sens.append((ng_s, rk.nd, rk.efficiency, rk.lpl))

    # ---- 3. Soil -------------------------------------------------------------
    rho_rows = sr.apparent_resistivities(S.wenner_readings)
    rho_mean = sum(r[2] for r in rho_rows) / len(rho_rows)
    rho = sr.design_resistivity(S.wenner_readings, S.seasonal_factor)

    # ---- 4. Earth resistance -------------------------------------------------
    r_rod = er.rod_resistance(rho, E.pit_pipe_length_m, E.pit_pipe_dia_m)
    r_pits = er.rods_in_parallel(r_rod, E.n_pits, E.pit_utilisation)
    ring_L = B.length_m + 2 * E.ring_offset_m
    ring_W = B.width_m + 2 * E.ring_offset_m
    d_ring = er.equivalent_ring_diameter(ring_L, ring_W)
    d_strip = er.equivalent_diameter_of_strip(E.ring_strip_width_m, E.ring_strip_thk_m)
    r_ring = er.ring_resistance(rho, d_ring, d_strip, E.ring_depth_m)
    raft_area = (B.length_m + 2 * E.raft_extension_m) * (B.width_m + 2 * E.raft_extension_m)
    r_raft = er.foundation_resistance(rho, raft_area)
    r_total = er.parallel([r_pits, r_ring, r_raft])
    r_lightning_only = er.parallel([er.rods_in_parallel(r_rod, E.n_lightning_pits, E.pit_utilisation), r_ring])
    n_pits_needed = er.min_pits_for_target(r_rod, E.pit_utilisation, [r_ring, r_raft], E.target_electrical_ohm)
    ring_mean_radius = d_ring / 2

    sens = []
    for rho_s in (50, 75, 100, 150, 200, 300):
        rr = er.rod_resistance(rho_s, E.pit_pipe_length_m, E.pit_pipe_dia_m)
        tot = er.parallel([er.rods_in_parallel(rr, E.n_pits, E.pit_utilisation),
                           er.ring_resistance(rho_s, d_ring, d_strip, E.ring_depth_m),
                           er.foundation_resistance(rho_s, raft_area)])
        sens.append((rho_s, tot))

    # ---- 5. Conductor sizing -------------------------------------------------
    i_f = cs.fault_current_ka(E.transformer_kva, E.transformer_z_percent, E.lv_voltage_v)
    s_gi = cs.min_area_mm2(i_f, E.fault_duration_s, E.k_gi)
    s_cu = cs.min_area_mm2(i_f, E.fault_duration_s, E.k_cu)
    gi_sel = cs.select_strip(s_gi, GI_STRIPS)
    cu_sel = cs.select_strip(s_cu, CU_STRIPS)

    # ---- 6. BOQ --------------------------------------------------------------
    n_air_rods = 20
    n_floor_dbs = 2 * B.habitable_floors
    items = boq.build_boq(B, E, n_dc, n_air_rods, n_floor_dbs, p["mesh"])

    res = {
        "building": {"L": B.length_m, "W": B.width_m, "H_roof_with_parapet": B.height_m,
                     "H_roof": B.roof_level_m, "floors": "Stilt + G+10"},
        "risk": {"Ad_m2": risk.ad_m2, "Nd_per_year": risk.nd, "C": risk.c, "Nc_per_year": risk.nc,
                 "required_efficiency": risk.efficiency, "LPL": risk.lpl},
        "lps": {"LPL_used": lpl, **p, "min_down_conductors": n_dc_min, "down_conductors_provided": n_dc,
                "max_dc_spacing_m": max_dc_spacing, "roof_mesh_m": [mesh_x, mesh_y],
                "side_flash_exposed_above_m": B.height_m - side_flash_height if side_flash_height else None},
        "soil": {"rho_mean": rho_mean, "rho_design": rho},
        "earth": {"R_single_pit": r_rod, "R_pit_group": r_pits, "R_ring": r_ring, "R_raft": r_raft,
                  "R_total": r_total, "R_lightning_only": r_lightning_only,
                  "target_electrical": E.target_electrical_ohm, "target_lightning": E.target_lightning_ohm,
                  "min_pits_for_target": n_pits_needed, "ring_mean_radius_m": ring_mean_radius},
        "ng_sensitivity": [{"Ng": a, "Nd": b, "E": c, "LPL": d} for a, b, c, d in ng_sens],
        "sensitivity": [{"rho": a, "R_total": b} for a, b in sens],
        "conductors": {"fault_kA": i_f, "S_GI_mm2": s_gi, "S_Cu_mm2": s_cu, "GI_strip": gi_sel, "Cu_strip": cu_sel},
        "boq_total_inr": boq.total(items),
    }
    return res, items, rho_rows


def write_outputs(res, items, rho_rows):
    OUT.mkdir(exist_ok=True)
    (OUT / "design_summary.json").write_text(json.dumps(res, indent=2, default=str))
    r, l, e, c, so, bq = res["risk"], res["lps"], res["earth"], res["conductors"], res["soil"], res["boq_total_inr"]
    ok_l = "PASS" if e["R_lightning_only"] <= e["target_lightning"] else "FAIL"
    ok_e = "PASS" if e["R_total"] <= e["target_electrical"] else "FAIL"
    md = f"""# Design Summary (auto-generated by `src/run_design.py`)

| Item | Value |
|---|---|
| Building | {res['building']['L']} m x {res['building']['W']} m, {res['building']['floors']}, roof +{res['building']['H_roof']} m (+{res['building']['H_roof_with_parapet']} m with parapet) |
| Collection area Ad | {r['Ad_m2']:,.0f} m2 |
| Expected strikes Nd | {r['Nd_per_year']:.4f} per year (1 strike every {1/r['Nd_per_year']:.1f} years) |
| Tolerable frequency Nc | {r['Nc_per_year']:.4f} per year |
| Required efficiency E | {r['required_efficiency']:.3f} |
| **Lightning Protection Level** | **LPL {l['LPL_used']}** |
| Rolling sphere radius | {l['sphere_r']} m |
| Roof mesh | {l['roof_mesh_m'][0]:.1f} x {l['roof_mesh_m'][1]:.1f} m (limit {l['mesh']} x {l['mesh']} m) |
| Down conductors | {l['down_conductors_provided']} nos (min {l['min_down_conductors']}), max spacing {l['max_dc_spacing_m']:.1f} m (limit {l['dc_spacing']} m) |
| Design soil resistivity | {so['rho_design']:.1f} ohm-m (measured mean {so['rho_mean']:.1f} x seasonal factor) |
| Single pit (GI pipe 50 mm x 3 m) | {e['R_single_pit']:.2f} ohm |
| Pit group ({E.n_pits} pits) | {e['R_pit_group']:.2f} ohm |
| Ring electrode | {e['R_ring']:.2f} ohm |
| Raft foundation | {e['R_raft']:.2f} ohm |
| **Combined earth resistance** | **{e['R_total']:.2f} ohm** (target <= {e['target_electrical']} ohm) -> {ok_e} |
| Lightning earth only (ring + 8 pits) | {e['R_lightning_only']:.2f} ohm (target <= {e['target_lightning']} ohm) -> {ok_l} |
| LV fault level | {c['fault_kA']:.1f} kA |
| Earth conductor (GI) | min {c['S_GI_mm2']:.0f} mm2 -> {c['GI_strip'][0]}x{c['GI_strip'][1]} mm strip |
| Earth conductor (Cu) | min {c['S_Cu_mm2']:.0f} mm2 -> {c['Cu_strip'][0]}x{c['Cu_strip'][1]} mm strip |
| Indicative cost | INR {bq:,.0f} (ASSUMED rates) |

## Wenner soil test (ASSUMED sample data)

| a (m) | R (ohm) | rho = 2 pi a R (ohm-m) |
|---|---|---|
""" + "\n".join(f"| {a} | {R} | {rho:.1f} |" for a, R, rho in rho_rows) + """

## Sensitivity: required LPL vs ground flash density Ng (the key assumption)

| Ng (flashes/km2/yr) | Nd (per year) | Required E | LPL |
|---|---|---|---|
""" + "\n".join(f"| {x['Ng']} | {x['Nd']:.4f} | {x['E']:.3f} | {x['LPL']} |" for x in res["ng_sensitivity"]) + """

## Sensitivity: combined earth resistance vs soil resistivity

| rho (ohm-m) | R total (ohm) |
|---|---|
""" + "\n".join(f"| {s['rho']} | {s['R_total']:.2f} |" for s in res["sensitivity"]) + """

## Bill of quantities (rates ASSUMED)

| Code | Description | Unit | Qty | Rate (INR) | Amount (INR) |
|---|---|---|---|---|---|
""" + "\n".join(f"| {i.code} | {i.description} | {i.unit} | {i.qty:g} | {i.rate:,.0f} | {i.amount:,.0f} |" for i in items) + f"""
| | **Total** | | | | **{bq:,.0f}** |
"""
    (OUT / "design_summary.md").write_text(md)
    return md


if __name__ == "__main__":
    res, items, rows = run()
    print(write_outputs(res, items, rows))
