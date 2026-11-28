# Earthing & Lightning Protection Design for a Stilt + G+10 Building

A complete, reproducible design of the **earthing system and lightning protection system (LPS)** for a
37 m high residential high-rise (20 m x 15 m plan, Stilt + G+10): risk assessment, air-termination and
down-conductor layout, integrated earthing design, conductor sizing, AutoCAD drawing set, Excel calculation
workbook and bill of quantities.

> **Educational / portfolio project.** Input data marked *ASSUMED* (ground flash density, soil test readings,
> transformer impedance, unit rates) are placeholders. A real project must use site data and be reviewed and
> approved by a licensed engineer.

## Headline results

| Item | Result |
|---|---|
| Structure | 20 m x 15 m, Stilt + G+10, roof +36 m (+37 m parapet) |
| Collection area / expected strikes | 46,778 m2 / 0.117 strikes per year (about 1 in 8.6 years) |
| Required efficiency (IEC 62305-2, simplified) | E = 0.953 -> **LPL I** |
| Air termination | 25x3 GI mesh **5 m x 5 m**, 20 rods, rolling sphere R = 20 m |
| Down conductors | **8 nos** (4 corners + 4 mid-points), max spacing 10 m, natural (column rebar) + test links at +1.5 m |
| Horizontal bonding rings | +9, +18, +27 m and roof (walls above +20 m are in the side-flash zone) |
| Earth termination | 50x8 GI **ring electrode** (Type B) + **raft rebar** + **16 earth pits** (GI pipe 50 mm x 3 m) |
| Design soil resistivity | 114.8 ohm-m (Wenner test mean x 1.25 seasonal factor) |
| Combined earth resistance | **0.97 ohm** (target <= 1 ohm) - lightning earth alone 2.1 ohm (target <= 10 ohm) |
| Earth conductor (27.8 kA, 1 s) | GI 50x8 mm (min 348 mm2) |
| Indicative cost | INR 5.1 lakh (**assumed** rates) |

Full tables: [`results/design_summary.md`](results/design_summary.md).

## Drawing set (AutoCAD DXF + PNG previews)

All drawings are generated from the same configuration as the calculations, so geometry and numbers always agree.
Open the `.dxf` files in AutoCAD / DraftSight / LibreCAD; PNG previews are in `drawings/png/`.

| No. | Drawing | Preview |
|---|---|---|
| DWG-01 | Typical floor plan with down-conductor columns | ![](drawings/png/DWG-01_typical_floor_plan.png) |
| DWG-02 | Roof plan - air-termination mesh (LPL I) | ![](drawings/png/DWG-02_roof_plan_air_termination.png) |
| DWG-03 | Elevation - down conductors, rings, rolling sphere | ![](drawings/png/DWG-03_elevation_down_conductors.png) |
| DWG-04 | Stilt-level / foundation earthing plan | ![](drawings/png/DWG-04_foundation_earthing_plan.png) |
| DWG-05 | Details - earth pit, test link, DC column | ![](drawings/png/DWG-05_details.png) |
| DWG-06 | Earthing & bonding schematic | ![](drawings/png/DWG-06_earthing_bonding_schematic.png) |

## Method

1. **Risk assessment** - collection area `Ad = L*W + 2(3H)(L+W) + pi(3H)^2`, strikes `Nd = Ng*Ad*Cd*1e-6`,
   tolerable frequency `Nc = 5.5e-3 / C`, required efficiency `E = 1 - Nc/Nd` -> LPL.
2. **LPS geometry** - rolling-sphere radius, mesh size and down-conductor spacing from the LPL
   (IEC 62305-3). Walls higher than the sphere radius get horizontal bonding rings.
3. **Soil resistivity** - Wenner 4-pin test `rho = 2*pi*a*R`, mean x seasonal factor.
4. **Earth resistance** - single pit (Dwight), pit group with utilisation factor, ring electrode (Sunde),
   raft foundation (disc equivalent), all in parallel. Sensitivity to soil resistivity included.
5. **Conductor sizing** - transformer fault level, adiabatic equation `S = I*sqrt(t)/k`, standard strip selection.
6. **BOQ** - quantities derived from the design; unit rates are editable inputs.

Key sensitivity: the LPL depends strongly on the ground flash density Ng. With Ng = 3 the result becomes LPL II,
with Ng = 2 LPL III (table in `results/design_summary.md`). The LPL-I choice here follows the assumed Ng = 5.

## Repository structure

```
src/lps_design/      calculation modules (risk, soil, earth resistance, conductor sizing, BOQ, config)
src/run_design.py    runs everything -> results/design_summary.{md,json}
tests/               unit tests (pytest)
drawings/            DXF generator, dxf/ and png/ outputs
excel/               workbook builder + Earthing_LPS_Calculations.xlsx (live formulas)
docs/design_basis.md design basis, formulas, assumptions
results/             generated summaries
```

## Quick start

```bash
pip install -r requirements.txt
python src/run_design.py              # calculations -> results/
python drawings/generate_drawings.py  # DXF + PNG drawings
python excel/build_workbook.py        # Excel workbook with live formulas
pytest                                # unit tests
```

Change any input in `src/lps_design/config.py` (building size, soil data, number of pits, ...) and re-run - the
numbers, drawings and BOQ update together. The Excel workbook has its own input sheet (blue cells).

## Assumptions and limitations

- Ground flash density, Wenner readings, transformer impedance, seasonal factor and all unit rates are **assumed**.
- Simplified risk method (collection area / C-factor approach); a full IEC 62305-2 risk analysis (R1-R4 components)
  is not performed. Check coefficient tables against the standard edition you cite.
- Earth resistance assumes homogeneous soil and ignores mutual coupling between ring, raft and pits - the
  result is optimistic and must be verified by a fall-of-potential test on site.
- k-factors for conductor sizing are typical design values; confirm with IS 3043 / IEC 60364-5-54.
- Floor layouts are schematic; only the column grid, DC positions and roof layout are design-relevant.

## Standards referenced

IEC / IS 62305 (Parts 1-4) lightning protection - IS 3043 earthing code of practice - IEC 60364-5-54 earthing
arrangements - IS 732 electrical wiring - NBC 2016 Part 4 (fire and life safety).

## Possible extensions

Separation-distance calculation - full IEC 62305-2 risk components - ETAP / CDEGS earthing grid study -
3D model (Revit / SketchUp) - lightning current / SPD coordination study - multi-soil-layer resistivity model.

## Author

[SUVADEEP MALLIK] - [Electrical Engineering] 
Licensed under the MIT License.
