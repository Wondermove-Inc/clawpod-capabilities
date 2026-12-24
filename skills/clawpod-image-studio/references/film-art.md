# Pictures for a film

You are the art department. Everything here goes into the film's project folder and starts from its `project.md`: copy the look and the fixed words letter for letter, save under the names below, and write the file into the picture column.

A video model repeats what it sees. One clear face, one clear body, plain backgrounds, even light: that is what keeps a person the same through twelve shots.

## Order

1. `refs/style.png`, one frame that shows light, colour and texture of the film. Look at it with the user's wish in mind: every other picture takes this look.
2. People, one after the other; then products and vehicles.
3. Places last, when the previs is done and `previs/out/floorplan-1.png` shows where windows, counters and doors are. No previs: right after the people.
4. Put all of them on one sheet and look at it once: do they belong to the same film? Colours that fight, two people who look alike, clothes with the same colour as the wall: change them now.

```bash
montage refs/*.png -geometry 480x480+12+12 -tile 4x -background '#F4F4F2' refs-sheet.jpg
```

## People

Two pictures each. The face appears large only once, because a face repeated in several panels comes out slightly different in each.

| File | Shape | Prompt |
|---|---|---|
| `refs/<name>-face.png` | `1:1`, `2K` | "Portrait photograph of <fixed words>. Head and shoulders, looking into the camera, neutral expression, mouth closed, hair away from the face. Even soft daylight, plain light-grey background, 85 mm lens, natural skin texture. One person, no text." |
| `refs/<name>-body.png` | `3:2`, `2K`, with the face picture as `image` | "The same person as in the picture, same face, same hair, same clothes: <fixed words>. Three full-body views side by side on a plain light-grey background: front, back, and three-quarter. Standing relaxed, arms at the sides, shoes visible, same height in all three. Even soft daylight, no text, no props." |

- Look at age, hair, buttons, bag side, shoes; the back view counts when the film shows somebody from behind. Something wrong: change that one thing by editing, not by a new draw.
- A real person: their own photo is the face picture. Crop and straighten it, do not redraw it.
- Clothes in clear single colours without small patterns or letters survive movement.
- A child, an old man, two women of the same age: write what tells them apart (glasses, height, hair length) into the fixed words.

## Product

Its real photo is the reference. Ask for front, back and one detail; cut it out and put it on a plain background (`photocraft.md`, "Cut out a product"): `refs/<product>-front.png`, `refs/<product>-back.png`. Never redraw label or logo. A shot in which the product stands still and large is best composited from the photo in the editor.

No photo yet (a product that is still being planned): draw one, and say that it stands in for the real one.

## Vehicle

`refs/<vehicle>-front.png` and `refs/<vehicle>-rear.png`, both three-quarter views, the same car, same colour, plain background; the open boot or the inside when the film shows it. With only one side the model turns it round.

## Place

| File | Prompt |
|---|---|
| `refs/<place>.png` | "Wide establishing photograph of <fixed words>, eye level, 24 mm lens, no people. <light and time of day of the film>." |
| `refs/<place>-detail.png`, when a shot is close | "Detail of the same place: <table by the window, counter, door>, same light, no people." |

It should have the layout of the floor plan: windows on the wall where the scene has them, the counter on its side, seen from where the first wide shot stands.

## First and last frames

For a clip whose model takes no reference video, or a shot that has to start on an exact picture. Give `image_generate` the rough frame first and the references after it:

```text
images: previs/out/frames/08-first.jpg, refs/minjae-face.png, refs/seoyeon-face.png, refs/street.png
Picture 1 is a rough blocking with plain shapes. Keep its framing, camera height, lens, positions and sizes exactly, and turn it into a finished film frame.
The blue capsule is MINJAE (picture 2): <fixed words>. The green capsule is SEOYEON (picture 3): <fixed words>. The place is picture 4.
At this moment: <what they do and feel, from the shot>.
<look>. No text, no logos, no plain shapes left.
```

Save as `frames/08-first.png`. For `frames/08-last.png` use the last rough frame and add the finished first one: "the same people, clothes, light and place as in picture 2, a few seconds later". Lay it over the rough frame at half opacity when in doubt: heads and horizon should fall on the same spot.

`aspectRatio` is the film's, `resolution` `2K`. `image_generate` takes five pictures at most: the rough frame, one per person (the body sheet when the shot shows them from head to toe), then product and place.

## Titles, logo, end card

Set in PhotoCraft, never drawn by a model: transparent PNG in the film's size, `edit/title-01.png`, `edit/endcard.png`, for the editor to lay over the picture. Same font, size and place through the whole film. In 9:16 keep the upper 12 % and lower 20 % free, since apps put buttons there.

```bash
photocraft-cli run --new '{"width":1080,"height":1920,"background":"transparent","name":"endcard"}' \
  --cmd type.create --params '{"x":540,"y":430,"text":"모락 텀블러","align":"center","font":"Noto Sans CJK KR","weight":900,"size":112,"color":"#FFFFFF","name":"Name"}' \
  --cmd layer.layerStyle.dropShadow --params '{"color":"#000000","opacity":45,"distance":4,"size":18}' \
  --cmd type.create --params '{"x":540,"y":540,"text":"32,000원","align":"center","font":"Noto Sans CJK KR","weight":500,"size":64,"color":"#FFFFFF","name":"Price"}' \
  --cmd layer.layerStyle.dropShadow --params '{"color":"#000000","opacity":45,"distance":4,"size":18}' \
  --out endcard.psd
photocraft-cli convert endcard.psd endcard.png
```

## Animation, clay, illustration

The same sheets in the film's look: take the `medium` and the look line of `project.md` into every prompt ("clean line art, soft cel shading, flat light, model sheet") instead of "portrait photograph" and "85 mm lens". Make one person first, show it, then the others with that picture as a reference for the style. Save them beside the photographs: `refs/2d-minjae-face.png`.

## Thumbnail and poster

From the finished film. Find the best frame: a face you can read, eyes open, something at stake, empty space for the title.

```bash
mkdir -p edit/poster && ffmpeg -v error -y -ss 38 -i edit/final.mp4 -vf "fps=4,scale=480:-2,tile=5x4" -frames:v 1 edit/poster/choose.jpg   # 20 frames from second 38 on
ffmpeg -v error -y -ss 39.25 -i edit/final.mp4 -frames:v 1 edit/poster/frame.png                                                     # the chosen one
```

A poster is taller than the film: extend the frame with `image_generate` (`aspectRatio: "2:3"`, `resolution: "2K"`, the frame as `image`): "Extend this film frame upward and downward to a poster. Keep the people exactly as they are; above them only dark rainy sky, below them wet street. No text." Then the title in PhotoCraft, on a gradient so that it reads:

```bash
convert edit/poster/tall.png -auto-orient -colorspace sRGB -units PixelsPerInch -density 72 -resize 1600x2400^ -gravity center -extent 1600x2400 PNG32:edit/poster/base.png
photocraft-cli run edit/poster/base.png \
  --cmd layer.newFillLayer.gradient --params '{"angle":90,"stops":[[0,"#05080F"],[1,"#05080F"]],"transparency":[[0,88],[0.36,30],[0.6,0]],"dither":true}' \
  --cmd type.create --params '{"x":800,"y":1980,"align":"center","text":"두고 간 우산","font":"Noto Serif CJK KR","weight":900,"size":210,"color":"#FFFFFF","name":"Title"}' \
  --cmd type.create --params '{"x":800,"y":2110,"align":"center","text":"비 오는 날엔, 들렀다 가세요","font":"Noto Sans CJK KR","weight":500,"size":58,"color":"#F3E6CF","name":"Line"}' \
  --cmd type.create --params '{"x":800,"y":2300,"align":"center","text":"카페 온기 · 브랜드 필름","font":"Noto Sans CJK KR","weight":500,"size":40,"color":"#C9CED8","name":"Credit"}' \
  --out edit/poster/poster.psd
photocraft-cli convert edit/poster/poster.psd edit/poster/poster.jpg --quality 92
```

Look at it small, as on a phone: the title has to read at 200 pixels. Too long for one line: break it between words into two `type.create` lines. The thumbnail is the same at 1280×720 from the frame itself: at most five words, title on the empty side, no line smaller than 60 points.
