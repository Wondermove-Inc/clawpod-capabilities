# Science and education

First the facts, then the picture. Write down before building: what is in it, in which order, how many, what moves where, what is true to scale and what not. Check each number against a source (textbook, NASA fact sheet, PubChem, the maker's data sheet), not against other renders: most pictures of DNA on the web turn the wrong way. What is not to scale is said in the picture in one small line ("부품 두께는 실제 비율이 아님").

One picture explains one thing. Leave out what the lesson does not need, and give the thing it is about the only strong colour; everything else stays quiet grey, white or dark.

| Subject | Parts | Watch |
|---|---|---|
| Molecules | `molecule(s, 'caffeine', 120)` fetches the real shape from PubChem (or takes an `.sdf`); `style='fill'` shows the room they take | usual colours: C dark, O red, N blue, H white, S yellow |
| DNA (`dna_facts.py`) | `dna(s, 'GATTACA…', nm=24)` right-handed, 2 nm wide, 10.5 pairs a turn, wide and narrow groove, A-T two bonds, G-C three; `['pairs']` can be moved one by one to open it | A-T and G-C only; the two strands run in opposite directions |
| Crystals, batteries, semiconductors (`battery.py`) | `graphene(s, w, d)`, `balls`, `sticks` for any lattice from coordinates | same scale for all atoms in one picture; true distance of the layers |
| Planets (`planet_sizes.py`) | `planet(s, '토성', d, at)` for 태양, 수성 … 해왕성, 달, 지구 with the true tilt; `PLANETS['토성']` = radius km, tilt, day h, distance AU, year; `stars(s, thing)`; turn with `s.spin(p, 1)`. Photo of the earth: `data3d.globe(picture=…)` | sizes and distances never fit in one picture: choose one, say so; one sun from one side, `s.world('#0A0D16', .2)`, `s.tone('film')` |
| Cells, organs, anatomy | own forms with `s.loft`, `s.tube`, `s.ball`, cut open with `s.cut`; organs as openly licensed models (NIH 3D, BodyParts3D CC BY-SA, Z-Anatomy CC BY-SA: name the source) | never invent anatomy; a schematic simple form with the right parts in the right place is better than a detailed wrong one |
| Physics experiments | `effects.rigid` really calculates falling, rolling, collisions; `s.follow(ob, 'location', f)` for a formula | say when time runs slower; no trick movement in something that teaches |

`from science import …`

**How it is told in a film** (`battery.py`, 11 s): the whole with its names (3-4 s, callouts) → close to the one thing that happens → the whole again, now one sees the result (the lamp is on). The same number of ions and electrons, in the right direction, is what a teacher checks first.

**Look.** `s.stage('soft', …, color='#DCE4EA')`, plastic and gloss, clear shadows: school book of today. `dark` with glowing parts only for things in the dark (space, light, nerves). Labels with `callouts`: name in bold, one fact below, never more than five at a time.

**Gives cheap work away:** glowing blue DNA in fog; atoms in rainbow colours; labels in English under a Korean lesson; everything floating without up and down; arrows in place of movement.
