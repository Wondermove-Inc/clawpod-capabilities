# Portraits, people at work, rooms, buildings, fashion

Read only the card you need and change its prompt to the brief. Except for craft and fashion they are **clean** pictures (`previews/prompts.jpg` shows results). A campaign with people or places (opening, season, travel) starts from an idea: `aim.md`. `$D` = `python3 <this skill>/scripts/develop.py`.

A real person, room or building stays the user's own photo, finished (`real-photos.md`). A generated person who could be taken for a real employee, customer or patient: say so when you deliver.

## Portrait and business profile

> Flattering business portrait of a Korean woman in her mid 40s, director of a company: warm confident smile, neat shoulder-length dark hair, well-cut navy jacket, ivory top. Head and shoulders, centered, facing the camera, the eyes one third from the top, some space above the head, so that it can be cropped to a square or a circle. Large soft light from the front left, gentle fill, a light in the eyes. Healthy natural skin with fine texture, not plastic. Plain light warm-grey background with a soft brighter area behind the shoulders, nothing else in it. Bright, clean, true colors. No text.

- An age as a number or decade, or everybody is 25. For character: glasses, a round face, grey at the temples.
- Not plastic: "fine skin texture" in the prompt, `$D portrait.png --contrast -5 --vibrance -8`, then grain (`light.md`, "Plastic surfaces").
- **Team page:** repeat all but the person word for word. Real photos from different places: cut out, one background for all, then `choose-and-match.md`.
- Look for: ears, collar, buttons, glasses; very white teeth.

## People at work

> Bright recruiting photograph for a Korean company: three colleagues between their late 20s and early 40s at a table with one laptop and a printed plan. A woman explains something on the plan with a pen, a man and another woman lean in and listen, smiling naturally, looking at the plan and at her, not at the camera. Neat clothes in white, light blue and navy. The group fills the right two thirds; the left third is a bright, softly blurred white wall without any object, empty for a headline. Fresh morning daylight from the left, true colors, natural skin. A light, tidy Korean office behind them. Every visible hand does one clear thing. No readable text, no logos.

- They do one nameable thing with one object and look at it. Two or three people; five laugh at a laptop. Count people, hands and fingers.
- Factory, clinic, kitchen, site: name the protective clothing of that job.

**Craft and reportage** is where traces of work belong:

> Documentary close photograph of a Korean shoemaker in his sixties pulling waxed thread through the welt of a brown leather shoe held between his knees. Framed from the chest to the knees, his face is outside the frame, both hands fully visible: the left holds the shoe, the right pulls the thread out to the right with a curved needle between thumb and index finger. Skin with dye stains. Camera at the height of the hands, 50mm lens, one metre away. A single small window behind him on the left lights the hands, the thread and the leather; the workshop behind drops into brown darkness with the shapes of wooden lasts. Canvas apron. Focus on the needle hand. Restrained brown and ochre colors, deep shadows with some detail left. No text, no logos.

"Korean craftsman" alone brings a hanbok and a paper lamp.

## Rooms

> Interior photograph for a home-interior company: the freshly renovated living room of a Korean apartment of about 100 square metres on a sunny morning. A 2.3 metre ceiling with a recessed edge of soft indirect light, a full-width balcony window with thin white curtains, pale oak floor, light-grey sofa, round oak table, a wall-mounted TV above a long low cabinet. Seen from the kitchen side, camera 120 cm high and level, all vertical lines vertical, the room visible from wall to wall, open floor in front. Sunlight falls across the floor. White walls are truly white, wood keeps its natural color, no orange tint. Tidy and lived in: a folded throw on the sofa, an open book and a cup on the table, one tall plant, nothing more. Outside the window bright apartment blocks and trees, no landmark. No people, no text.

- Say from where the room is seen, name the furniture and two or three traces of life, and what lies outside the window. Hotel: a folded robe, a tray with two cups, a lit bedside lamp.
- Look for: bent uprights (`real-photos.md`, "Leaning verticals"), sun from two windows, chair legs that merge.

## Buildings

> Architectural photograph for a company brochure: a new six-storey headquarters, ground floor plus five equal floors above, light-grey brick with large windows, on a street corner in Seoul shortly after sunset. Seen from across the crossing at street level, two sides visible, the whole building inside the frame with calm sky above it, all vertical lines vertical. Clear sky, deep blue fading to soft peach at the horizon; every floor warmly lit from inside; an inviting glass entrance throws light on the pavement; young trees and low planting along the facade; two small figures walking in. A clean street without cables, vehicles or signs. Crisp, high-end. No text, no logos, no landmark tower.

- Count the floors in the result: every "six-storey" draw so far had five. When the number matters, edit the best picture ("add one more identical floor below the roof, keep everything else") and count again, or tell the user.

## Fashion

**Campaign** (lookbook, brand picture): season and place are the idea; the garment is large and gets the best light.

> Lookbook photograph for a Korean brand's winter coats, the coat is the hero: a woman of about 30 crosses a narrow Seoul street in the first snow at blue hour, in a long camel wool coat with a wide collar, one hand holding it closed at the neck, large flakes caught on the shoulders and in her hair. Framed from the knees up, slightly low camera, 70mm lens, she fills the right half and walks toward the light, face turned to it, eyes half closed with pleasure. Warm light from a shop window on the left makes the wool glow and shows its long soft fibres; the street behind sinks into deep blue with a few round golden lights. Colors: camel, deep blue, warm gold. Mood: quiet, tender, elegant. Coat and face sharp, snow soft. No text, no logos, no bag.

Shoes, bag, watch as hero: camera close and at its height, where it is used.

**Clean** (shop, cut and fall of the garment):

> Fashion photograph of a Korean woman of about 30 walking past a rough concrete wall in Seoul on a cloudless late afternoon in October. She wears a knee-length beige cotton-gabardine trench coat, open, over a grey crew-neck knit and straight dark indigo jeans, black loafers. Full figure from the shoes to a little space above the head, camera at hip height and level, 70mm lens from six metres, she walks to the left and looks past the camera, weight on the front foot, the coat hem swinging back with heavy folds. Low hard sun from the front left: one long sharp shadow of her on the wall to the right, the shadow side stays open and slightly blue. Only concrete and pavement in cool grey behind her. Natural proportions, natural skin. No text, no logos, no bag.

- Fabric with its weight, how it falls; a step instead of a pose; a ground whose colour lets the garment stand out.
- The seller's real garment: its photo as `image` with "same cut, seams, buttons, length and color", then compare each of these five at full size.
- Look for: legs too long, buttons on both sides, a belt that ends in the cloth.
