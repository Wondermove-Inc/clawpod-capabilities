# Choose one, match several

`D` stands for `python3 <this skill>/scripts/develop.py`.

## Choose between variants

Two or three, each with its own reason, never the same prompt again. Campaign: a different idea in each. Clean: a different frame, light side or styling.

```bash
montage variants/*.png -auto-orient -set label '%[fx:t+1]  %f' -geometry '600x600>+10+10' -tile 3x -pointsize 32 -background '#F4F4F2' choose.jpg
```

Look at the sheet small first, then open the best two at full size. In this order; the first point that fails decides:

1. **The job:** the right thing, the right number, the asked shape, empty space where text goes.
2. **At phone size:** the main thing is found in a second. Still true with the picture turned grey?
3. **Truth:** label, cut, face, building as they really are.
4. **Idea** (campaign): name, taste, scent or season is visible without the title. **Light:** one side, shadows agree, things stand on the ground (`light.md`).
5. **Faults at 100 %:** hands, eyes, ears, letters, edges, repeated patterns, chair legs.
6. **Material:** skin, cloth, metal, food look like what they are.
7. **Character:** which one would somebody remember?

A small fault in the best picture is repaired (edit, crop, retouch); a dull picture without faults is not chosen. Compare the critical spot side by side:

```bash
convert a.png b.png -gravity center -crop 700x700+0+0 +repage +append spot.png
```

The user should decide: send `choose.jpg`, name your pick by its number and the reason in one sentence, and go on with it. Otherwise pick and go on.

## Several of one kind (menu, product row, colours)

Write everything that must be the same once, and repeat it word for word; only one sentence changes. Attach the first good picture as reference for the others: "Same picture as the reference, same glass, camera, light, background, size and position; only the drink and its garnish change."

> Menu photograph of one iced drink in a clear straight glass, standing exactly in the center on a pale beige surface in front of a plain pale beige background of the same color. The glass fills 65% of the height, its base one sixth above the bottom edge. Eye level with the middle of the glass, 100mm lens, the whole glass sharp. Bright soft light from the left, one long clean highlight on the left side of the glass, one short soft shadow to the right. The drink: strawberry latte, a thick layer of red strawberry purée with fruit pieces at the bottom, cold white milk above it with a soft marbled transition, ice, one halved strawberry on top. Fresh, appetizing, true colors. Nothing else in the picture. No straw, no text, no logos.

Shop page: white main picture (`real-photos.md`, "Product on white"), three-quarter view, back, material, size next to a hand, in use.

## Several pictures that look like one shoot

**Generated ones** are made alike from the start: first picture as reference, the same words, one sentence changed (above; it works the same for people and rooms). That does more than any correction afterwards.

**Then match.** Choose the hero: the picture with the best light and a true white, not the most colourful. First give it its own finish (`real-photos.md`): a bluish white in the hero makes the whole set bluish. Then the others follow it.

```bash
$D a.jpg@82,41 b.jpg@20,48 c.jpg@8,20 --match hero.jpg@27,83 --out matched/
montage hero.jpg matched/*.jpg -geometry 'x500>+6+6' -tile 3x set.jpg
```

- `@X,Y` = the same kind of white in each photo (plate, wall, paper), in percent from the left and top, lit by the main light. The light on it becomes the hero's in colour and strength, and everything else moves with it as if the lamp had changed: skin, food and grey keep their relation to white. Contrast and colour strength follow a little.
- White with white: a grey studio wall in the hero and a white shirt in the others makes everybody dark. No common white: leave `@…` out. The light is guessed from the greyest parts and followed at 60 %. Good for one place under different light.
- One picture still sticks out: run it alone with `--match` and a slider on top, for example `--exposure -0.3`, or `--strength 60`.

Originals are never written over: a taken name becomes `a-2.jpg`, and every line says what was written.

Look at `set.jpg` from a distance: does one picture jump out? Then check three things at full size:

| Check | If wrong |
|---|---|
| Skin: neither grey, orange nor pink next to the hero | `--strength 50`; for people judge the faces, not the walls behind them |
| Brand colour or product colour, against the real one | `develop.py` keeps pure colours pure. Still off: read the spot from a white on the same product; or place the logo file again. Keep the area from the original only when the original had no colour cast, otherwise the old cast comes back |
| Brightness of faces or plates | `--exposure` ±0.2 for that picture |

What no colour match joins: portraits before different streets, hard sun next to soft window light, a wide phone photo next to an 85mm one. Give all of them the same background, the same crop and head size, or use fewer. A set of five that belong together beats eight that do not.

**Mixed with generated pictures:** the real photos are the hero, never the other way round. Generated ones are usually too clean, too warm and too contrasty: `--match`, then grain (`light.md`, "Plastic surfaces").

**Feed or product grid:** same shape, same size of the subject, its base on the same line. Order light and dark, near and far so that neighbours differ.

`previews/one-set.jpg` shows five phone photos from five restaurants before and after.
