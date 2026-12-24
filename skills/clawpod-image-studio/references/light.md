# Light and lens

Tables to look things up. What the picture is for and what the prompt says: `aim.md`.

## Light in the prompt

Add "window outside the frame", or it is drawn into the picture. In a dark campaign: "dark background, the hero bright".

| Wanted | Words |
|---|---|
| 뜨거운, 강한 | "hard side light, a coloured glow in the background, crisp highlights, deep shadows, the hero itself bright" |
| 차가운, 맑은 | "cool light from one side, a thin rim of light along the edges, blue open shadows, wet highlights" |
| 계절, 바깥 공기 | "low sun from behind right, warm rim light on the edges, long shadows, hazy depth behind" |
| 신선한, 깨끗한 | "bright soft window light from behind left, light open shadows, clean whites, neutral white balance" |
| 청량한, 여름 | "late-morning sun from behind right shines through the glass, a sharp shadow with a bright coloured patch" |
| 부드러운, 뷰티 | "large soft light just above the camera, a white surface below, almost no shadow, fine skin texture" |
| 고급스러운 제품 | "one long clean highlight along the left side, plain dark background, lighter behind the object" |
| 아늑한 저녁 | "a table lamp in the frame is the main light, warm glow on the wall, deep blue dusk in the window" |

Matte and rough surfaces want light from low on the side, shiny ones a large soft reflection, glass a bright background behind it.

## Lens, distance, height

| Subject | Lens, distance | Camera height |
|---|---|---|
| Face, profile | 85mm, 2 m | eyes |
| Full figure, fashion | 70mm, 6 m | hip, level |
| People at a table | 35mm, 2 m | their eyes, seated |
| Hands at work | 50mm, 1 m | the hands |
| Plate, pot, bowl | 85mm | 40° above the table |
| Burger, cake, tall drink | 100mm | level with its middle |
| Table for many, flat lay | 50mm | straight down |
| Product | 100mm | its shoulder, upright edges vertical |
| Room | 24mm | 120 cm, level, all verticals vertical |
| Building | 24mm, across the street, two sides visible | 1.6 m, all verticals vertical |

Say what is sharp ("the whole cup sharp, the street behind it soft"), not the f-number: `f/1.8` blurs half the product. "8K, masterpiece, hyper-realistic" buy nothing.

## Look at the light in the result

- Shadows fall away from one side; under every object a thin dark line where it stands. None: it floats.
- Shiny things and both eyes show the same source at the same spot.
- Clean: white things are white. Orange or grey: `scripts/develop.py photo.png@X,Y` (`real-photos.md`) is quicker than another draw.
- Campaign: cover the title. Is the idea still visible in a second? If it could sell any other product, the idea is missing, not the light.
- The hero too dark as a small picture on a phone: `--exposure 0.5`, or "the picture is bright overall" in the prompt.

A cut-out goes into a scene with the same light side, camera height and shadow edge as its own photo. Read those three from the photo and write them into the scene's prompt.

## Plastic surfaces

Fine grain at the final size takes the digital smoothness off skin, walls and sky (2000 px; half the `attenuate` for 1000 px):

```bash
convert shot.png \( +clone -colorspace Gray -fill gray50 -colorize 100 -attenuate 0.5 +noise Gaussian -blur 0x0.6 \) \
        -compose SoftLight -composite -quality 93 shot_grain.jpg
```
