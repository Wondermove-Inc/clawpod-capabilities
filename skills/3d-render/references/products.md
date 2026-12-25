# Products, packaging, food and drink

`import packs as pk, food as fd` in the scene. Every pack returns `(group, parts)`, has its true size in every unit of the studio, stands at `at` and takes a print: `art=` from `s.art(...)` or a picture of the user. All of them side by side: `previews/packs.jpg`.

| Call | What |
|---|---|
| `pk.can(s, name, art=)` | 57 × 146 mm slim can; print area 179 × 112, middle in front. `parts['ring']` lifts: `s.turn(p['ring'], t, (50, 0, 0))` |
| `pk.bottle(s, name, kind=, art=, fill=, liquid=)` | wine, soju, beer, juice, dropper, perfume, pet, pump |
| `pk.jar` `pk.tube` `pk.cup` `pk.bag` `pk.card` | cream jar, cosmetic tube, paper cup with lid and sleeve, shopping bag, business card |
| `pk.carton(s, size=(w,d,h), front=, side=, top=)` | folding box; `parts['lid']` opens: `s.turn(p['lid'], t, (-118, 0, 0))` |
| `pk.pouch(s, w=, h=, d=, art=)` | filled stand-up pouch with creases |
| `pk.phone(s, screen=)` `pk.laptop(s, screen=)` | screens show the picture as it is; phone 390 × 844, laptop 16:10 |
| `pk.droplets(s, thing, n)` | cold and wet; they move with the thing |
| `fd.citrus(s, name, 'yuzu', d, 'slice'|'half'|'whole')` `fd.ice` `fd.leaf` `fd.burst(s, at, t)` `fd.flame(s, at=wick, h=32)` | fruit, ice, leaf, spray, candle flame with its light |

Any other product: outline first. Turned things `s.lathe`, flat things with a contour `s.plate` (or `s.svg` from the logo or drawing), bodies that change section `s.loft`, handles and cables `s.tube`, openings `s.cut`. Then the parts that make it believable: parting line (a 0.4 mm gap between two shells), screws or feet, buttons with a gap round them, a material change, the print. The user has CAD: `s.load` (STEP: SKILL.md).

**Only a photo of the product.** Turned, boxy or flat things (bottle, tin, box, tube, lamp, phone case, sign): build them from the photo. Count the proportions in the picture against one size you know or assume, take the colours from it, cut the label out of the photo (`clawpod-image-studio`) and print it; say at the end which sizes you assumed. Shoes, clothes, bags, food, faces, anything soft or intricate: a film made from the photo itself is better, with `clawpod-higgsfield` or `clawpod-video-studio`; go that way at once, and use 3D for what stands around it: logo, title, packaging.

**The user's artwork.** PNG or PDF page as picture, SVG for solid or foil parts. Flat faces: `s.print(ob, 'label.png', w=mm, side='front')`; round: `at=(degrees from the front, height)`. Finish: `matt`, `gloss`, `sticker`, `metal` (ink on a can), `foil gold` (silver, copper, black, `#…`), `emboss`. Foil on a light ground: a dark one (`foil black`, `foil #1D3FBF`) stays readable in every light, gold and silver only away from the highlight.

## Pictures

| Wanted | Do |
|---|---|
| 쇼핑몰 흰 배경 | `s.stage('shop')`, `turn=20, up=8, fill=.8`; the ground is exactly #FFFFFF with a soft shadow. All views of one product: same lens and height, only `turn` changes |
| 상세페이지 첫 화면, 캠페인 | one idea and a set of the product's world: `hand_wash.py`, `citrus_ade.py` |
| 색상별 | loop over the colours in one scene, one `s.render` each, or in a row with `s.copy` |
| 분체도장·도료 | `mat='powder coat #…'` (`gloss`, `coarse`) |
| 투명 PNG | `s.stage('shop')`, `s.alpha = True` |

## Films

- **Turntable:** endless for a shop page: `s.spin(product, 1)` over the whole length loops without a jump, 6-8 s. For an ad it comes to rest with the name in front: `s.turn(product, (-.2, 2.8), frm=-400, ease='land')`, then 1.5 s still, with a light that travels over it (`s.light_move`).
- **Device or premium** (`speaker_film.py`): close details first, in 2 s each (what the hand touches, the surface with the name, a side), the whole thing last, words beside it.
- **Fast social** (`soda_film.py`): cuts every 1.2 s, thing in motion at the cut, ground colour jumps with the cut, one close-up with an action, all variants at the end.
- **Unboxing** (`gift_box_film.py`): arrives, opens, rises, turns to the name, opens again.
- **App** (`phone_app_film.py`): screens are `s.art`, so real words and numbers stay sharp; second phone behind for depth.

Drinks: `'juice #FFBE2A depth 95'` shows its full colour through 95 mm. The colour of the ground is seen through it: a warm ground keeps yellow drinks appetising, blue turns them green. Bubbles are small glass balls, ice comes in different turns, one slice breaks the rim.
