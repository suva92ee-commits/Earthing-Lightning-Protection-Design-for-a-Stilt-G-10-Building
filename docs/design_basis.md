# Design basis

## 1. Building
- Plan 20 m x 15 m, structural grid 5 m x 7.5 m (columns A-E / 1-3).
- Stilt (3.0 m) + ground + 10 floors at 3.0 m each: roof slab +36.0 m, parapet to +37.0 m.
- Roof structures: lift machine room (LMR) and stair head room (SH), both +3.0 m, two overhead tanks (OHT).
- RC frame, raft foundation, transformer 1000 kVA, DG set and LT room at stilt level (south-west corner).

## 2. Risk assessment (simplified IEC 62305-2)
| Symbol | Meaning | Value |
|---|---|---|
| Ng | ground flash density | 5 fl/km2/yr (ASSUMED) |
| Cd | location factor | 0.5 (urban, surrounded by similar-height objects) |
| C2 | structure | 1.0 (RC, common roof) |
| C3, C4, C5 | contents, occupancy, consequences | 1, 1, 1 |

`Nc = 5.5e-3 / (C2*C3*C4*C5) = 5.5e-3`, `Nd = 0.1169`, `E = 1 - Nc/Nd = 0.953` -> **LPL I**
(E > 0.95). Because E is only just above 0.95, the sensitivity to Ng is documented in the results.

## 3. Air termination (LPL I)
- Rolling sphere R = 20 m, mesh 5 m x 5 m, 25x3 GI tape (75 mm2 > 50 mm2 minimum).
- Rods 16 mm dia x 1 m on parapet corners/mid-points, LMR, SH and OHT (20 nos). Roof metalwork bonded.

## 4. Down conductors
- Spacing <= 10 m on a 70 m perimeter -> minimum 7; **8 provided** (symmetric layout).
- Natural: >= 2 x 16 mm reinforcement bars per DC column, continuous over the full height, welded/lapped; continuity
  verified by measurement. Test link at +1.5 m.
- Because H = 37 m > R = 20 m, walls above +20 m are exposed to side flashes: horizontal bonding rings at +9, +18, +27 m
  and roof, with facade metalwork bonded to the nearest ring.

## 5. Earth termination (integrated system)
- Type B ring electrode, 50x8 GI strip, 1 m from the building, 0.8 m deep.
- Raft foundation reinforcement bonded to the ring at the 8 DC positions.
- 16 earth pits (GI pipe 50 mm x 3 m, bentonite/GEM backfill, test chamber) on a pit line 3.5 m from the building,
  spacing >= 6 m (2 x pipe length): E1-E8 for electrical equipment, L1-L8 for the lightning group.
- All earths bonded at the Main Earth Bus Bar (MEBB) in the LT room.

## 6. Equations
| Item | Formula |
|---|---|
| Wenner resistivity | rho = 2 pi a R |
| Vertical pipe | R = rho / (2 pi L) * (ln(8L/d) - 1) |
| Ring electrode | R = rho / (2 pi^2 D) * [ln(8D/d) + ln(4D/h)] |
| Plate / raft (disc) | R = rho / (4 r), r = sqrt(A/pi) |
| Pit group | R = R1 / (n * eta) |
| Combined | 1/R = sum(1/Ri) |
| Earth conductor | S = I sqrt(t) / k |
| Fault current | I = kVA / (sqrt3 * V * Z%) |

## 7. Items to verify before any real use
1. Local ground flash density and a complete risk analysis (IEC 62305-2).
2. Soil resistivity survey and fall-of-potential test of the finished earth system.
3. k-factors and minimum conductor sizes against the cited standard editions.
4. Local code requirements (NBC / BNBC), fire-safety and utility-company requirements.
5. Current schedule of rates for the BOQ.
