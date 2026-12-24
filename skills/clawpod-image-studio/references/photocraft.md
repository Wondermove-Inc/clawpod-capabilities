# PhotoCraft recipes

Every block below was run with PhotoCraft 0.24.6 on the agent image; most edits take under a second. Copy one, change the file names, positions, text, and colors, and look at the result.

## Get the pictures ready

Bring every picture to an upright RGB PNG at 72 ppi, and bring the edits of a photo to the photo's size: the image tool returns 1K or 2K pictures, a phone photo is larger. The blocks below use these names.

```bash
png() { in=$1; out=$2; shift 2; convert "${in}[0]" -auto-orient -colorspace sRGB -units PixelsPerInch -density 72 "$@" "PNG32:$out"; }
png photo.jpg photo.png                      # any photo
png product.jpg product.png                  # one product on a plain background
SIZE=$(identify -format '%wx%h!' photo.png)
png edited.jpg edited.png -resize "$SIZE"    # what image_generate returned for photo.png
png plate.jpg plate.png -resize "$SIZE"      # that photo with a flat green background
png icon.jpg icon.png                        # a drawing on flat magenta
```

## How a command works

```bash
photocraft-cli info photo.png | jq '{width, height}'
photocraft-cli run photo.png \
  --cmd layer.newAdjustmentLayer.curves --params '{"points":[[0,0],[64,54],[192,204],[255,255]],"name":"Contrast"}' \
  --cmd layer.newAdjustmentLayer.vibrance --params '{"vibrance":20}' \
  --out graded.psd
photocraft-cli convert graded.psd graded.jpg --quality 90
```

- `run` opens a file (or `--new '{"width":1080,"height":1350}'`), runs the `--cmd` steps in order, and saves. A new layer becomes the selected layer, and the next step acts on it. A wrong command or parameter stops with an error that names it, and nothing is saved.
- Coordinates are pixels from the top left; `rect` and `box` are `[x, y, width, height]`. Type size is in points, equal to pixels at 72 ppi.
- Keep the master as `.psd`: layers, masks, and type stay editable. `convert` makes the flat copies; its "layers flattened" line is normal. A large master, such as a poster, may answer "explicit approval required" when reopened: add `--approve-high-memory` to `run` or `convert`; it is a memory switch, not a question for the user.
- Look up a command before first use, since PhotoCraft updates often: `photocraft-cli commands --filter shadow`, then `photocraft-cli commands layer.layerStyle.dropShadow` for its parameters. There are about 1,000.
- To look at a result, convert it to PNG or JPG and open that file.
- Blur, sharpen, and Camera Raw (`filter.*`) need memory: with 4 GB a 12 MP photo works and Camera Raw on 50 MP stops with "not enough working memory"; with 2 GB all of them stop. Then use `scripts/develop.py` for light and colour (`real-photos.md`), and make a blurred or sharpened copy with ImageMagick (`convert in.png -blur 0x12 out.png`, `-unsharp 0x1.2+0.6+0.01`); place either as a layer. Selections, masks, adjustment layers, layer styles, type, and resizing all work.
- An apostrophe inside `--params '…'` is written `\u0027`.

## Cut out a product

Give a box that fits around the object with a little room. Good for one object on a plain background; check inside handles and between straps.

```bash
photocraft-cli run product.png \
  --cmd select.object --params '{"rect":[350,110,1000,830]}' \
  --cmd select.refineEdge --params '{"radius":3,"smooth":10,"shiftEdge":-15,"decontaminate":true,"output":"newLayerWithMask"}' \
  --out product_cut.psd
photocraft-cli convert product_cut.psd product_cut.png
```

## Cut out a person, hair, or anything on a busy background

Let the model find the outline, and keep the photo's own pixels. First edit the photo with `image_generate`, at the photo's own shape: "Keep the subject exactly the same: face, hair, pose, clothes, light, framing. Replace the whole background with flat pure green #00FF00, evenly lit, no shadow." Use magenta `#FF00FF` when the subject has green in it. Then lay that plate over the original, select everything that is not green, throw the plate away, and mask the original:

```bash
photocraft-cli run photo.png \
  --cmd file.placeEmbedded --params '{"path":"plate.png","smartObject":false}' \
  --cmd select.magicWand --params '{"x":3,"y":3,"tolerance":50,"contiguous":false}' \
  --cmd select.inverse \
  --cmd layer.delete \
  --cmd select.refineEdge --params '{"radius":1.5,"shiftEdge":-30,"decontaminate":true,"output":"newLayerWithMask"}' \
  --out subject.psd
photocraft-cli convert subject.psd subject.png
```

Look at `subject.png` on a dark and on a light background. Green left over: raise `tolerance` in steps of 20. Holes in the subject: lower it. A pale rim, common on photos over 2000 px: add `--cmd select.modify.contract --params '{"radius":4}'` before `select.refineEdge`. An outline that is off by a few pixels means the plate moved: make the plate again.

## Cut out a person without `image_generate`

`rembg` (MIT, model Apache-2.0) finds people, hair included, in about 2 seconds and 1.6 GB of memory. The first use downloads about 700 MB; `PIP_USER=0` because the pod's setting breaks the environment otherwise.

```bash
[ -x ~/cut/bin/python ] || { python3 -m venv ~/cut && PIP_USER=0 ~/cut/bin/pip install -q "rembg[cpu]"; }
cat > cut.py <<'PY'
import sys
from PIL import Image, ImageOps
from rembg import new_session, remove
photo = ImageOps.exif_transpose(Image.open(sys.argv[1])).convert("RGB")
remove(photo, session=new_session("u2net"), only_mask=True).save(sys.argv[2])
PY
~/cut/bin/python -I cut.py photo.jpg mask.png
convert photo.jpg -auto-orient mask.png -alpha off -compose CopyOpacity -composite PNG32:subject.png
```

Look at it on green: `convert subject.png -background '#30C060' -alpha remove look.jpg`. Something of the neighbour came along: paint it black in the mask (`convert mask.png -fill black -draw 'rectangle 2600,300 3200,1500' mask.png`).

Nothing may be installed, or no network: `select.object` takes only a part of a person, so add and subtract boxes, and look at the selection in red after each:

```bash
photocraft-cli run photo.png \
  --cmd select.object --params '{"rect":[1120,660,1580,2020]}' \
  --cmd select.object --params '{"rect":[1140,1140,720,1100],"mode":"add"}' \
  --cmd select.object --params '{"rect":[2250,2140,410,620],"mode":"subtract"}' \
  --cmd layer.newFillLayer.solidColor --params '{"color":"#FF0000"}' \
  --cmd layer.setProps --params '{"opacity":0.5}' \
  --out selection.png
```

The boxes are right: replace the two last steps by `select.refineEdge` as above.

## Transparent icon, sticker, or illustration

Generate it on flat green or magenta (whichever the drawing does not use), then remove that color. A soft shadow in the drawing usually needs `tolerance` 90.

```bash
photocraft-cli run icon.png \
  --cmd select.magicWand --params '{"x":3,"y":3,"tolerance":90,"contiguous":false}' \
  --cmd select.inverse \
  --cmd select.refineEdge --params '{"radius":1.5,"shiftEdge":-30,"decontaminate":true,"output":"newLayerWithMask"}' \
  --cmd layer.matting.defringe --params '{"width":3}' \
  --out icon_cut.png
```

## Keep everything except one changed area

An AI edit redraws the whole picture, so faces, text, and colors elsewhere shift a little. Put the edited picture over the original and show only the area that was meant to change. Everything outside stays pixel for pixel the original.

```bash
photocraft-cli run photo.png \
  --cmd file.placeEmbedded --params '{"path":"edited.png","smartObject":false}' \
  --cmd select.rect --params '{"x":345,"y":0,"width":150,"height":285}' \
  --cmd select.modify.feather --params '{"radius":6}' \
  --cmd layer.layerMask.revealSelection \
  --cmd layer.setProps --params '{"name":"AI edit"}' \
  --out merged.psd
```

The two pictures must line up. When the photo's shape is not one of the tool's aspect ratios, crop it to the nearest one first and edit that crop. Take in everything that should change, such as the object with its shadow and reflection, and stop at things that should stay. `select.object` with a box follows an uneven outline.

## Put a product in a new scene

Background first, then the soft contact shadow, the cut-out, and type on top. Center the shadow under the middle of the product's base, slightly wider than the base; its ellipse half-width and half-height are the two numbers after the center.

```bash
convert product_cut.png -trim +repage -units PixelsPerInch -density 72 product_trim.png
convert -size 640x160 xc:none -fill '#2A1408' -draw 'ellipse 320,80 190,24 0,360' -blur 0x12 -units PixelsPerInch -density 72 contact_shadow.png
photocraft-cli run --new '{"width":1080,"height":1350,"name":"promo"}' \
  --cmd layer.newFillLayer.gradient --params '{"from":"#F7E7D6","to":"#E8B98A","angle":90,"dither":true}' \
  --cmd file.placeEmbedded --params '{"path":"contact_shadow.png","center":[455,1096],"smartObject":false}' \
  --cmd layer.setProps --params '{"name":"Contact shadow","blend":"Multiply","opacity":0.7}' \
  --cmd file.placeEmbedded --params '{"path":"product_trim.png","center":[540,830],"scale":68}' \
  --cmd type.create --params '{"x":540,"y":210,"text":"겨울 한정 머그","align":"center","font":"Noto Sans CJK KR","weight":900,"size":112,"color":"#3A1F0E","name":"Title"}' \
  --cmd type.create --params '{"x":540,"y":290,"text":"따뜻함이 오래가는 도자기 · 350ml","align":"center","font":"Noto Sans CJK KR","weight":500,"size":38,"color":"#6B4426","name":"Subtitle"}' \
  --cmd shape.create --params '{"kind":"roundedRect","rect":[390,1215,300,84],"radii":42,"fill":"#C8452B","name":"Badge"}' \
  --cmd type.create --params '{"x":540,"y":1272,"text":"12,900원","align":"center","font":"Noto Sans CJK KR","weight":700,"size":44,"color":"#FFFFFF","name":"Price"}' \
  --out promo.psd
photocraft-cli convert promo.psd promo.jpg --quality 90
```

For a photographed scene, generate the empty scene with `image_generate` (say where the product will stand and where the light comes from) and open it instead of `--new`. Blur the scene a little with ImageMagick when the product should stand out. Match the light with a `curves` or `colorBalance` layer with `"clipToPrevious":true` right after placing the product.

## Titles on a photo

A dark gradient under the text keeps it readable. The next line's baseline sits about 1.2 × its size lower.

```bash
photocraft-cli run photo.png \
  --cmd image.crop --params '{"x":0,"y":30,"width":512,"height":288,"targetWidth":1280,"targetHeight":720,"resample":"preserveDetails"}' \
  --cmd layer.newFillLayer.gradient --params '{"angle":0,"stops":[[0,"#000000"],[1,"#000000"]],"transparency":[[0,0],[0.4,20],[1,85]],"dither":true}' \
  --cmd type.create --params '{"x":1230,"y":290,"align":"right","text":"집에서 만드는","font":"Noto Sans CJK KR","weight":900,"size":92,"color":"#FFFFFF","name":"Line 1"}' \
  --cmd layer.layerStyle.stroke --params '{"size":8,"position":"outside","color":"#1A0E08"}' \
  --cmd type.create --params '{"x":1230,"y":450,"align":"right","text":"카페 라떼","font":"Noto Sans CJK KR","weight":900,"size":132,"color":"#FFD23F","name":"Line 2"}' \
  --cmd layer.layerStyle.stroke --params '{"size":10,"position":"outside","color":"#1A0E08"}' \
  --cmd layer.layerStyle.dropShadow --params '{"color":"#000000","opacity":60,"distance":8,"size":16}' \
  --out thumb.psd
photocraft-cli convert thumb.psd thumb.jpg --quality 90
```

For a paragraph give a box, and lines break between words; text past the box is cut off, so make it tall enough: `{"box":[80,80,840,400],"text":"…","size":40,"leading":64}`. Fonts: `photocraft-cli run photo.png --cmd type.fonts`; the image has Noto Sans and Noto Serif CJK KR. A brand font the user supplies works after `mkdir -p ~/.fonts && cp brand.ttf ~/.fonts/`.

Emoji are not in the type fonts (★ ♥ ✓ → are). Draw one as a picture and place it like a logo:

```bash
printf '<meta charset="utf-8"><body style="margin:0;font:200px Noto Color Emoji">🎉' > emoji.html
chromium --headless --no-sandbox --hide-scrollbars --default-background-color=00000000 --window-size=260,260 --screenshot=emoji.png "file://$PWD/emoji.html" 2>/dev/null
```

## Change only the text, price, or logo later

Open the master, find the layer id, change that one layer. The answer lists the new `bounds`: compare them with the badge or box behind the text, and lower `size` with `type.setStyle` when it grew past it.

```bash
photocraft-cli info promo.psd | jq -r '.. | objects | select(has("id") and has("kind") and has("name")) | "\(.id)\t\(.kind)\t\(.name)"'
ID=$(photocraft-cli info promo.psd | jq -r '[.. | objects | select(.name? == "Price" and has("id"))][0].id')
photocraft-cli run promo.psd --cmd type.edit --params "{\"layer\":$ID,\"text\":\"9,900원\"}" --out promo_v2.psd
```

Without a master, cover the old text by restoring the background there (small: `paint.spotHealing`; large: an AI edit kept to that area), then set new type on top.

## Logo

```bash
photocraft-cli run thumb.psd \
  --cmd file.placeEmbedded --params '{"path":"logo.png","center":[130,640],"scale":60}' \
  --cmd layer.layerStyle.colorOverlay --params '{"color":"#FFFFFF","opacity":100}' \
  --out thumb_logo.psd
```

Leave out `colorOverlay` to keep the logo's own colors. Use the file the user supplied. When it is a JPG on white, remove the white first with the icon recipe above.

## Retouch a portrait or product

Light and colour come first (`real-photos.md`); a warm or contrast layer on top of that turns skin red. This softens blotches on a layer of its own, so the original stays underneath; at 60 % and above the pores are gone.

```bash
SIZE=$(identify -format '%wx%h!' photo.png)
convert photo.png -resize '1200x1200>' -selective-blur 0x4+8% -resize "$SIZE" smooth.png
photocraft-cli run photo.png \
  --cmd file.placeEmbedded --params '{"path":"smooth.png","smartObject":false}' \
  --cmd select.colorRange --params '{"select":"skinTones","fuzziness":40}' \
  --cmd select.modify.feather --params '{"radius":4}' \
  --cmd layer.layerMask.revealSelection \
  --cmd layer.setProps --params '{"name":"Skin","opacity":0.4}' \
  --out portrait.psd
photocraft-cli run photo.png --cmd paint.spotHealing --params '{"points":[[214,118]],"size":10,"hardness":60}' --out healed.png
```

`paint.spotHealing` takes several `points` as one stroke, for a blemish, dust, a stray hair, and for things that lie on one surface (`real-photos.md`, "Disturbances"). Anything else: an AI edit, and keep only that area.

## Mockup: put a design on a screen, poster, or box

`quad` is where the design's corners land: top left, top right, bottom right, bottom left.

```bash
photocraft-cli run --new '{"width":1200,"height":800}' \
  --cmd layer.newFillLayer.solidColor --params '{"color":"#DAD7D0"}' \
  --cmd file.placeEmbedded --params '{"path":"promo.jpg","center":[600,400],"scale":50}' \
  --cmd edit.transform --params '{"quad":[[380,120],[800,180],[790,690],[400,740]]}' \
  --cmd layer.layerStyle.dropShadow --params '{"color":"#000000","opacity":45,"distance":22,"size":40,"angle":130}' \
  --out mockup.png
```

## The same look on many pictures

```bash
mkdir -p raw graded && cp photo.png product.png raw/   # or: for f in in/*; do png "$f" "raw/$(basename "${f%.*}").png"; done
echo '[["image.adjustments.curves",{"points":[[0,0],[64,58],[192,202],[255,255]]}],["image.adjustments.vibrance",{"vibrance":18}],["file.automate.fitImage",{"width":1600,"height":1600,"dontEnlarge":true}]]' > look.json
photocraft-cli batch --actions look.json --in raw --out graded --format jpg --quality 90
```

## Another size of the same design

Each size is its own layout. Change the canvas, then move and resize the layers for it. When the background is a photo and the new shape is wider or taller, extend that photo first with `image_generate` at the new `aspectRatio`, then place it right above the background: `--cmd layer.select --params '{"layer":<id of the bottom layer>}'` before `file.placeEmbedded`.

```bash
layer() { photocraft-cli info promo.psd | jq -r --arg n "$1" '[.. | objects | select(.name? == $n and has("id"))][0].id'; }
photocraft-cli run promo.psd \
  --cmd image.canvasSize --params '{"width":1080,"height":1080,"anchor":"bottom"}' \
  --cmd edit.transform --params "{\"layer\":$(layer Title),\"dy\":205}" \
  --cmd edit.transform --params "{\"layer\":$(layer Subtitle),\"dy\":195}" \
  --cmd edit.transform --params "{\"layers\":[$(layer product_trim),$(layer "Contact shadow")],\"scaleX\":78,\"scaleY\":78,\"dy\":35}" \
  --out promo_square.psd
```

## Print

Count pixels first: 300 per inch of paper. A4 is 2480 × 3508, A3 is 3508 × 4961; add 35 on every side for a 3 mm bleed. Bring the picture to that size before setting type, so letters stay sharp, and set 300 ppi last.

```bash
photocraft-cli run photo.png \
  --cmd image.crop --params '{"x":74,"y":0,"width":364,"height":511,"targetWidth":2550,"targetHeight":3578,"resample":"preserveDetails"}' \
  --cmd type.create --params '{"x":1275,"y":3100,"align":"center","text":"송년의 밤","font":"Noto Sans CJK KR","weight":900,"size":300,"color":"#FFFFFF","name":"Title"}' \
  --out poster.psd
photocraft-cli run poster.psd --cmd layer.flattenImage --cmd image.mode.cmyk --cmd image.imageSize --params '{"resolution":300}' --out poster_print.tif
photocraft-cli convert poster_print.tif poster_print.pdf
```

The CMYK profile is PhotoCraft's generic one; a print shop's own profile goes through `edit.convertToProfile`.

## Web files and enlarging

```bash
photocraft-cli convert promo.psd promo.webp --quality 82
photocraft-cli run photo.png --cmd image.imageSize --params '{"percent":200,"resample":"preserveDetails"}' --out large.png
convert large.png -unsharp 0x1.2+0.6+0.01 photo_2x.png
```
