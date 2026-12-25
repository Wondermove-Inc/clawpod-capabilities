# Data and maps

A 3D chart is for a title, a stage, a film, a cover. For reading many exact values a flat chart is better; say so when the user needs a table for a report. What makes it honest:

- Heights start at zero and are proportional: `h = scale(values, tallest)`, and `h(v)` for every column. No cut axis. Negative values go down from the same line.
- Same footprint for all columns. A region pushed up as a whole looks larger because it is wide: put equal columns on a flat map (`korea_stores.py`); raise whole regions only for a value per area (density).
- Every foot visible, every value written next to its column, unit, date and source in the picture. Long lens (80-110) and not under 40° for maps, so that perspective does not shrink the ones behind.
- One strong colour for what the message is about, one quiet colour for the rest.

`from data3d import …`

| Wanted | Do |
|---|---|
| Column chart | `bars(s, [('1분기', 128), …], unit='억 원', highlight='4분기', rises=(.5, 1.6), turn=…, tilt=…)`: zero line, height lines, the value on every column with all the decimals the data have (3.2 stays 3.2; `fmt=` only to round on purpose). Negative values hang under the zero line, names stand in front on a low plinth, long ones break into lines. A missing value: leave it out and say so |
| Korea (`korea_stores.py`) | `land = base(s, 400)` whole country with 울릉도·독도, `area = regions(s, 400, h=6)` gives `{'서울': object, …}`. 16 시·도 as of October 2026: 광주 and 전남 are one, 전남광주통합특별시. `regions(s, 400, within='서울')` gives the 구 (or 시·군) of one part; same `within` for `base`. Place the columns by hand near `area[name].location` where they would hide each other |
| Growing | `rise(s, columns, (1, 2.4), each=.1)`: they come up through the floor at their finished height, so nothing is squashed and the end is exact. Order them by size |
| Numbers in the scene | `tag(s, '214', (x, y, z), 14, tilt=camera's up)`; titles and sources with `callouts.caption` |
| Routes (`routes_globe.py`) | `g = globe(s, 200, marked='KOR')`, `arc(200, (lat, lon), (lat, lon))` is the real shortest way, `effects.draw` lets it grow; give line and pins the globe as parent, turn the globe slowly |
| Real land (`jeju_model.py`) | `g = terrain(s, lat, lon, (km, km), width=420, exaggerate=3)`; `g.at(lat, lon)` is the point on it, `effects.draw(s, '길', g.path([(lat, lon), …], lift=.5), 1.2, time=(1, 5))` draws a route. Low sun from the side (`up` 20-25) shows the form. Say the exaggeration in the picture |
| Network, growth | `science.balls` and `sticks` from coordinates; `effects.draw` for links that arrive; `effects.swarm` for thousands |

Data come from the user or from a source you can name; examples get invented companies. Sources of the shapes stand ready in `data3d.SOURCES` and belong into a small line of the picture: the Korean borders (통계청 SGIS, 공공누리 1유형, CC BY 4.0) ask for it.

**Look.** Matt material, soft light, a coloured ground clearly darker or lighter than the land. **Gives cheap work away:** glossy rainbow bars, a tilted pie, text lying on the floor where nobody can read it, numbers sitting in the bar, crumbs of islands, borders of ten years ago.
