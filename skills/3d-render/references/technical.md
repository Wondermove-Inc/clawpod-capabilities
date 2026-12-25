# Technical: exploded view, cut-away, mechanism, assembly guide

Parts: `kit/technical.py`, words and dimensions: `kit/callouts.py`. Samples: `gearbox.py` (film: apart → meshing → end card), `pump_cutaway.py` (film: cut open, water running), `assembly_guide.py` (drawing, still). Unit `mm`, every part built along z with its foot at 0, then grouped and laid down with `s.put(group, turn=(0, 90, 0))`.

**Decide first**
- What must the viewer understand? *Which parts are in it* → exploded. *What happens inside* → cut-away. *What moves what* → mechanism. *What do I do now* → line drawing, one step a picture.
- The order of the parts along the axis, read from the real thing. CAD assembly: `solidcraft-cli run --in x.step --out x.3mf` (cad-3d) gives one file with every part in its place: `g = s.load('x.3mf'); p = {o.name: o for o in s.parts(g)}`, then `explode(s, [p['몸체'], p['기판'], p['뚜껑'], screws], ...)`; paint each. Only a photo or a name: build it the way such machines are built, go on, and say at the end which parts are assumed.
- Which four to seven parts get a name. The rest stays silent.

**Do**
- `gear, ring_gear, rack, bolt, nut, washer, bearing, bush, spring, shaft, prism` have real proportions, threads, chamfers. Two gears of one module mesh at `m*(z1+z2)/2`; `phase()` gives the turn at which teeth meet gaps, `train()` and `planetary()` turn everything in the true ratio.
- `explode(s, [part, part, [bolts]], gap, open=(1, 3.4), close=(7, 9))`: the parts part one after the other and come back in the opposite order. More gap where a small part would hide behind a big one: `gap` may be a list. `close=6.6` puts it together on a cut. `apart()` does the same for a still. Frame the opened state with `extent(s, unit, 5.5)`.
- `section(s, [housing, cover], quarter(s, unit))` cuts for real and paints the cut faces. Cut housings; leave shafts, balls, bolts, impellers whole, as in every textbook. `live=True` lets the cut open in the film (move the tool it returns; plain housings only, it is computed again in every frame).
- `callout()`: names on one line above and one below, lines straight up or down, never crossing; what lies behind the words goes out of focus by itself. Name in the user's words, second line one fact (material, teeth, size).
- `line_look(s, things, accent={part: '#FFE3D6'})` turns the scene into a drawing; `s.camera(..., flat=True)`. `number()`, `arrow()`, parts list below. Blueprint: `paper=fill='#12386B', line='#CFE3FF'`.
- Set: `s.stage('soft', extent(...), color='#CBCDCF')`; measure the light on the opened state, or the ends go dark. One accent colour on one part (seal, cut face).

**Gives cheap work away**
- Teeth that cut into each other, wheels turning the same way, all parts moving at once and stopping dead.
- Chrome on everything. Mix: satin steel, blasted aluminium, dark housing, one polished surface, one colour.
- Bolts without holes, holes without bolts, a shaft that ends inside nothing. Look along the axis once (`look(thing)`).
- Names nobody can read: nothing below 1.9 % of the picture's height, no more than seven, off while the parts move.
- Numbers from nowhere. Teeth, ratio, torque, material come from the user or stay out.
