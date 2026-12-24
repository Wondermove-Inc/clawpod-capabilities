# Photos the user took

The aim: the same photo, taken by somebody who knows how. Nobody should think of a filter. Work on light, colour, frame and disturbances; the shape of faces, products, food and rooms changes only when the user asks for it, and then do it.

`scripts/develop.py` has the sliders of a raw editor and works on any pod: about 5 seconds for 12 megapixels, 50 megapixels under 1 GB. It needs numpy (`python3 -m pip install --user numpy` if missing) and ImageMagick. Wide iPhone colours (Display P3) are converted, not dulled. It never writes over the original, and keeps transparency in PNG, WebP and TIFF.

```bash
D="python3 <this skill>/scripts/develop.py"
convert photo.jpg -auto-orient -resize '1600x1600>' look.jpg      # open this and judge
```

An iPhone `.heic`: try it like any photo first. "Cannot read it" (happens, the decoder on the agent image does not know every kind): make a JPG, the colour profile goes along:

```bash
python3 -m pip install --user -q pillow pillow-heif
python3 -c "import sys, pillow_heif; from PIL import Image, ImageOps; pillow_heif.register_heif_opener()
for f in sys.argv[1:]:
    im = Image.open(f); ImageOps.exif_transpose(im).convert('RGB').save(f.rsplit('.', 1)[0] + '.jpg', quality=95, icc_profile=im.info.get('icc_profile'))" *.[hH][eE][iI][cC]
```

## Judge first

Write one line per point, then use only the recipes that apply, in this order.

1. **Frame:** level? verticals upright? what can be cropped away?
2. **Colour:** is something white really white? Yellow, green (LED, trees), blue (shade)?
3. **Brightness:** can you see the main thing at phone size? Sky or plate white without detail?
4. **Flat:** no real black, no real white, like behind fog?
5. **Noise:** coloured speckles in dark areas at full size?
6. **Disturbances:** bin, cable, finger, stain, somebody walking through.

Too small, blurred by movement, or face and plate burnt out white: no recipe brings that back. Say it in one sentence, ask for another photo of the series, and make the best of this one meanwhile.

## Tilted

Take two points on a line that is level in reality: angle = atan((y2 − y1) / (x2 − x1)); turn by the opposite. It enlarges just enough to leave no empty corners.

```bash
A=-1.8
convert photo.jpg -auto-orient -distort SRT "%[fx:cos($A*pi/180)+max(w/h,h/w)*abs(sin($A*pi/180))] $A" -quality 95 level.jpg
```

## Leaning verticals

Read one upright edge far left and one far right, top and bottom point each, in pixels of the full photo. Each top point moves above its bottom point; the bottom stays.

```bash
# left edge 512,672 -> 378,2079   right edge 2462,800 -> 2597,2095
convert photo.jpg -auto-orient -virtual-pixel black -distort Perspective \
  "512,672 378,672  378,2079 378,2079  2462,800 2597,800  2597,2095 2597,2095" -quality 95 upright.jpg
```

Crop the thin black wedge at the bottom. A tower taken from its foot would become a fat block: move the top points only half of the way.

## Yellow indoor light, any colour cast

Name something that is white or grey in reality, **in the main light, not in shadow**: `@82,41` = 82 % from the left, 41 % from the top. Paper, plate, wall, shirt; not wood, brass, cream or oily paper. The answer shows the colour found there.

```bash
$D photo.jpg@82,41 --warmth 14 --tint 5 --exposure 0.6 --contrast 15 --vibrance 5 --out clean.jpg
```

`--warmth 14 --tint 5` gives food its gold back **after** `@X,Y` has taken a cast away; without a white spot about `6` is enough, 14 turns it orange. `0` for products and documents, `5` for people. The whole picture turned blue or green: the spot was coloured, take another. Nothing white in it: `--warmth -15` in steps of 5, and compare skin. Window and lamp together: correct for the light on the main thing, leave the other as it is. Coloured reflections on black leather or steel stay; only a new photo away from the coloured wall helps.

**Neon and coloured lamps** (a blue or pink sign beside the food): no white spot, it makes the rest bluer. Calm only the colours of the sign, then warm the whole:

```bash
convert photo.jpg -auto-orient -units PixelsPerInch -density 72 PNG32:n.png
photocraft-cli run n.png --cmd image.adjustments.hueSaturation --params '{"blues":{"saturation":-75},"magentas":{"saturation":-70},"cyans":{"saturation":-40}}' --out n2.png
$D n2.png --exposure 0.5 --shadows 25 --contrast 15 --warmth 14 --tint 3 --vibrance 8 --out calm_neon.jpg
```

## Dark

```bash
$D photo.jpg --exposure 1.3 --shadows 55 --contrast 30 --warmth 8 --out bright.jpg
```

`exposure` 1 is twice the light, bright areas do not burn out. Dark places look right when they stay the darkest: with `--shadows` above 70 give `--contrast` with it, or the photo looks like a bad HDR.

## Backlit: dark face, bright background

First look at what should be white on the person: shirt, teeth, eyes. Grey or dull: backlit, go on. Already white: the exposure is right and the skin **is** that dark. Leave it, do not lighten it.

```bash
$D photo.jpg --shadows 90 --exposure 1.0 --highlights -20 --contrast 10 --out face.jpg
```

Not enough, or the room should stay calm: one version for the room, a brighter one for the person, and the person's mask between them (`mask.png` from `photocraft.md`, "Cut out a person without `image_generate`"). The mask is made a little smaller and soft, or a light rim shows around the hair; sizes for 12 MP.

```bash
$D photo.jpg --shadows 60 --exposure 0.4 --highlights -15 --out room.jpg
$D photo.jpg --shadows 85 --exposure 1.0 --highlights -20 --contrast 12 --out person.jpg
convert room.jpg person.jpg \( mask.png -morphology Erode Disk:12 -blur 0x10 \) -composite -quality 95 face2.jpg
```

## Flat, hazy

```bash
$D photo.jpg --stretch 80 --contrast 25 --vibrance 15 --out clear.jpg
```

Fog, or a deliberately soft picture: `--stretch 30`.

## Noise

After brightening. Colour speckles go, a little grain stays; smooth is worse than grainy. About 12 seconds for 16 megapixels.

```bash
convert bright.jpg -colorspace YCbCr -separate \( -clone 0 -wavelet-denoise 1% \) \( -clone 1,2 -wavelet-denoise 5% \) \
        -delete 0-2 -set colorspace YCbCr -combine -colorspace sRGB -quality 95 calm.jpg
```

## Disturbances

Crop first. `paint.spotHealing` (`photocraft.md`) removes more than dust: a phone or a cat on the floor, a switch or an air conditioner on the wall, up to about 8 % of the picture's width, as long as **one** surface lies behind it. Paint over the thing and its shadow with a brush a little wider than it. A bag in front of sofa, wall and floor turns to mush: an edit with `image_generate`, and only that area kept over the original.

## Finish by kind

**Food.** Recipe for yellow light, then crop until the dish fills two thirds of the frame, one side cut by the edge. Phone away, crumbs off the rim. Red and gold carry the appetite: `--warmth` and `--tint` before `--vibrance`, which stays below 15 or the food turns to plastic. Delivery apps show it as a small tile: check it at 200 px.

**Portrait.** Judge at the face, not at the background. Contrast low (`5` to `10`), warmth `3` to `6`, no `--vibrance` above 8. Then skin in `photocraft.md`, "Retouch a portrait or product": pimples may go, moles, scars and wrinkles stay. Do not whiten eyes or teeth. Eyes on the upper third, more room on the side they look to.

**Room.** Level and verticals first. The white spot lies in **daylight** (sofa, door, sheet), never on a wall lit by a lamp, or the room turns blue. For a listing or booking page be generous with light: `$D room.jpg@21,78 --exposure 2 --shadows 50 --contrast 30 --highlights -30 --warmth 8 --tint 4` made a dusky living room bright; an already light one needs `--exposure 0.6`. The window stays the brightest thing. Pull a crooked chair or a cable out with an edit; walls, floor and what is outside stay true.

**Product on white, with its own shadow.** The photo's own shadow looks real, a drawn one seldom does. `--exposure` so that the product is right, cut it out, push only the background to white, lay the product back on:

```bash
$D product.jpg@10,10 --exposure 0.6 --shadows 30 --contrast 20 --out p.jpg        # 10,10 lies on the grey or white background
convert p.jpg -units PixelsPerInch -density 72 PNG32:p.png
photocraft-cli run p.png --cmd select.object --params '{"rect":[130,280,2960,2960]}' \
  --cmd select.refineEdge --params '{"radius":3,"smooth":10,"shiftEdge":-15,"decontaminate":true,"output":"newLayerWithMask"}' --out p_cut.psd
photocraft-cli convert p_cut.psd p_cut.png
convert p.jpg -colorspace Gray -blur 0x6 -level 25%,78% -colorspace sRGB PNG24:shadow.png     # lower 78 until the corners are pure white
convert shadow.png p_cut.png -composite -quality 93 white.jpg
```

On a patterned or coloured floor: cut out and draw the shadow (`photocraft.md`, "Put a product in a new scene").

## Last step

Sharpen once, at the final size, then compare with the original side by side. Skin orange, whites blue, a bright line around dark edges, sky with bands: halve the last number.

```bash
convert clean.jpg -resize 1600x1600 -unsharp 0x0.8+0.7+0.01 -quality 88 final.jpg
convert photo.jpg -auto-orient -resize x900 a.png; convert final.jpg -resize x900 b.png; convert a.png b.png +append compare.jpg
```

`previews/real-photos.jpg` shows these recipes on real photos, before and after.
