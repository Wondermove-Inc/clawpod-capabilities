# What belongs on the sheet

Every sheet: title and number, scale with paper size, date, revision, unit, notes with the assumptions. One subject per view. Thick for what is cut, medium for what is seen, thin for dimensions and furniture; nothing written across lines; texts 2.0 mm or more on the paper. If a sheet gets crowded, split it (배치 / 치수 / 전기) or take larger paper before making text smaller.

Never invent: code compliance, load ratings, test results, standard numbers you have not looked up. Say once, where it matters, who has to confirm.

| Drawing | A professional looks for | Usually confirmed by |
|---|---|---|
| Floor plan, interior | overall and room dimensions on the outside, wall types told apart, door swing and width, 실명·면적 and the basis of the area (안쪽 치수 or 벽 중심), 창호표, north, aisles that really are free (900 and wider for one person, 1200 for two are common planning values) | site measurement; 건축사 for permits, structure, fire partitions |
| Shop, kitchen, clinic | equipment to size with its door/drawer side, water, drain and power beside it, one interior elevation with heights, seats counted | equipment supplier's data sheet |
| Event, seating | hall columns and doors, booth numbers, aisle widths, exits and extinguishers kept free, seats per row counted | venue and fire authority |
| Electrical plan | outlets with height, circuits named to the panel, switches beside the door's lock side, legend with counts | 전기 설계·시공 책임자 |
| 단선결선도 | sizes from `load_table`, never from memory; incoming cable, main breaker AF/AT, every feeder with number, load, breaker, cable; 부하표 with phase, VA, A and totals; earth; spare circuits | the same; breaker, cable, voltage drop and short-circuit values are the engineer's |
| Network, CCTV | device names that match the list, cable type, tray route, rack positions, what the cameras see | cable lengths on site |
| 피난안내도 | seen the way the reader stands (turn the plan so that up is ahead), 현재 위치, two routes where there are two stairs, extinguisher, hydrant, 완강기, large text, no dimensions or codes | building's 소방안전관리자 |
| P&ID | every vessel, pump, valve and instrument with a tag that appears in a list, flow arrows, line size and material, normally closed valves, drains; not to scale | process engineer |
| Part drawing | views in third angle and in line, section where there are inner shapes, every size once, overall size, hole callouts `4×Ø6.6`, fits with their deviations, datums that the tolerances name, finish, 재질·수량·표면처리, general tolerance | assembly conditions; the shop |
| Site plan | boundary with lengths, distances from the building, road width, entrances, bays numbered and counted, areas and ratios, north | 지적측량, 건축사 |
| Laser, CNC | closed outlines at 1:1, no double lines, slot width = measured thickness, kerf left to the shop, engraving on its own layer, material and count | a test cut |

The kit chooses among 1/20, 25, 30, 40, 50, 60, 100, 150, 200, 250, 300, 400, 500 …; on A3 that is mostly 1/50 to 1/100 for interiors and 1/200 to 1/300 for sites, 1:1 or 1:2 for small parts. Give `scale=` when the client or an authority asks for a certain one. Numbers A- 건축, I- 인테리어, E- 전기, T- 통신, M- 기계, P- 배관, F- 소방 are usual.

## Electrical sizes

The order is load current ≤ breaker rating ≤ permissible current of the cable (KEC 212.4.1). `electric.py` holds IEC 60364-5-52 Annex B values (KS C IEC 60364-5-52 is the Korean edition) for copper, multicore, one circuit, 30 °C in air:

| mm² | 2.5 | 4 | 6 | 10 | 16 | 25 | 35 | 50 | 70 | 95 |
|---|---|---|---|---|---|---|---|---|---|---|
| 90 °C (F-CV; HFIX taken the same), three phase, in conduit (B2) | 26 | 35 | 44 | 60 | 80 | 105 | 128 | 154 | 194 | 233 |
| same, clipped to a wall (C) | 30 | 40 | 52 | 71 | 96 | 119 | 147 | 179 | 229 | 278 |
| 90 °C, single phase, B2 | 30 | 40 | 51 | 69 | 91 | 119 | 146 | 175 | 221 | 265 |

Several loaded circuits in one conduit: × 0.80 (2), 0.70 (3), 0.65 (4), 0.60 (5); 40 °C: × 0.91. The figures come from published copies of the tables that agree with each other ([sorivocable.com](https://sorivocable.com/cable-ampacity-cross-section-guide/), [welibaba.com](https://welibaba.com/en/cable-ampacity-calculator)), not from the standard itself. So they are good for a plan and a quotation; write in 주기 that cable size, breaker, breaking capacity (kA), earth-fault protection and coordination are fixed by the responsible electrical engineer. Voltage drop in volts: 17.8 × L(m, one way) × I(A) ÷ (1000 × mm²), times √3 for three phase, times 2 for single phase; `electric.py` computes exactly this, without power factor or reactance, which is the safe side for ordinary sizes. Limits on a low-voltage supply, from the supply point to the appliance: 3 % for lighting, 5 % for the rest (KEC 232.3.9, read in two copies of the rule: [cq4l.com](https://cq4l.com/kec232/), [samchon.org](https://samchon.org/docs/posts/voltage-drop-calculation-guide.html)); the feeder's own drop counts too, so keep something in hand. It needs the length: ask for it or leave the column out. HFIX single wires are read from the multicore table as well, a little below what single wires in conduit are allowed. Motors: check the starting current with the breaker maker's table.
