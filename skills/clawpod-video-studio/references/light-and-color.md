# Light and colour over a whole film

One picture with good light is Image Studio's business (`clawpod-image-studio`, `references/light.md`). A film adds three questions: which world is it, does the light stay where it was from shot to shot, and do clips from different models and cameras look like one camera?

## 1. The purpose decides the look

| Film | Look sentence |
|---|---|
| **Campaign:** ad, launch, brand film, drama, music | an idea, about three colours, a mood, light that glows. "Photoreal commercial, warm amber light against deep teal evening, cream highlights, light mist, a glow around the product, rich contrast" |
| **Clean:** explainer, interview, lecture, recruiting, health, how-to | bright, true colours, people at their best. "Photoreal, bright soft daylight, clean whites, natural skin, one fresh green accent, airy and tidy" |

The palette and the mood belong in the look sentence, so that every prompt carries them. An ad that is only bright and clean is forgotten; a recruiting film in grey truthful light makes people look tired. Documentary roughness only when the user asks for it.

Models take light words literally: "falls into darkness" is a black picture, "no fill" half a face missing, "a dark edge" an outline, "softbox" a lamp in the room. Say what is seen: "her face is clearly visible, the side away from the window a little darker".

## 2. Light plan, one line per place

Write it under the places in `project.md` before the first prompt. Name the source by what it is and where it stands in the room, never "from the left": left changes with the camera.

> 카페: 늦은 오후, 북쪽 큰 창에서 부드러운 푸른빛이 주광. 카운터 위 전구가 따뜻하게 보조. 문 쪽은 어둡다.

The place's fixed words say the same in English ("the only daylight comes through the big window behind the counter"). Then work out for every shot on which side of the frame the source falls. In the previs plan (x to the east, y to the north):

| Source is in the | camera looks north | east | south | west |
|---|---|---|---|---|
| north | behind the subject | frame left | behind the camera | frame right |
| east | frame right | behind the subject | frame left | behind the camera |
| south | behind the camera | frame right | behind the subject | frame left |
| west | frame left | behind the camera | frame right | behind the subject |

Put that side into the shot's own words (`en` in `scene.json`, or the prompt): "soft window light from frame left, the far side of her face a little darker, both eyes clearly visible". In a conversation it is left for one and right for the other. Models like light from the left in every shot, and that is the commonest reason why two good clips do not cut together.

- **Time runs forward.** One time of day per scene, written in every prompt. Sun height and colour change only with the scene.
- **Depth.** The background a little darker or lighter than the face, never the same. It works in bright films too.
- **Source in the picture:** lamp, window, screen, headlights. The viewer believes light whose origin is seen once.
- **Faces:** light from the side the person looks to, slightly above the eyes. Source behind the subject: add "a glowing outline around the hair, the face softly lit and clearly visible".

| Scene | Words that hold over many clips |
|---|---|
| 하루의 시작, 희망 | early sun low through the window, pale gold on the wall, long soft shadows, clear air |
| 정직한 일상, 고객 이야기 | bright soft window light, clean whites, natural skin with a light in the eyes |
| 제품이 주인공 | one long clean highlight along the product, background glowing from amber to deep brown, the whole product clearly visible |
| 긴장, 비밀 | a warm lamp beside the face, deep blue room behind, the eyes clearly visible |
| 혼자, 밤의 사무실 | the screen's cool glow on the face, one warm desk lamp far behind, city lights out of focus |
| 비, 이별 | blue dusk, wet street reflecting amber shop signs, warm light behind the glass |
| 무대, 발표 | bright warm spotlight on the speaker, thin glowing haze, rows of heads as dark shapes |

## 3. Match every clip to one

Choose the **hero shot**: the best face of the film, or the product in its true colour. Everything else moves towards it. Order: match first, one look over all of it last.

```bash
python3 <skill folder>/scripts/grade.py match clips/03-b.mp4@1.5 clips/01-a.mp4@1 clips/02-a.mp4@2 -o grade
```

`grade/01-a.cube` and so on, and `grade/sheet.jpg` with every clip before and after, under the hero. `@` is a second in which the clip looks as it mostly does. Without more, it takes a colour cast away and leaves brightness nearly alone, right for shots of different places. A warm room with something grey or white in it keeps its warmth; with nothing grey it can only guess, and says so. Two shots of the same scene, or the same person: give a spot that is the same thing in both, read from full-size frames.

```bash
ffmpeg -v error -ss 1.5 -i clips/03-b.mp4 -frames:v 1 hero.png && ffmpeg -v error -ss 1 -i clips/01-a.mp4 -frames:v 1 a.png
python3 <skill folder>/scripts/grade.py match clips/03-b.mp4@1.5 clips/01-a.mp4@1 -o grade --same 885,215,50,40 745,265,30,25
```

- The spot is `x,y,width,height`, first in the hero, then one per clip, `-` where it is not seen. Take the lit side of the forehead or cheek in both, not once the shadow side: the picture gets far too bright otherwise. Next best: a white shirt, a grey wall. A second `--same` with a dark thing matches contrast too.
- It prints both spots before and after. Skin of every tone has its colour between 30° and 60°; under 25° is pink, over 65° is yellow or green. The lit side of a light East Asian face has a light of 57–72, strength 17–32.
- Too much of it, a glowing wall, noise in the shadows: `--strength 0.6`.
- One file with several places in it (`film.mp4@12 film.mp4@40`) gives one `.cube` for each.

Then look at the shots in the order of the film, as small pictures: `grade.py sheet out/film.mp4@2 out/film.mp4@5 …`. The one that jumps out is the one to correct. A brand colour or product is compared with the user's photo at full size.

**A single clip that is wrong by itself**, before matching. `grade.py bake "…" grade/01-a.cube` turns any of these into a `.cube`:

| Wrong | Chain |
|---|---|
| Too dark | `curves=master='0/0 0.12/0.17 0.3/0.5 0.62/0.95 1/1'`, half as strong for a little |
| Yellow lamps | `colortemperature=temperature=9500:mix=0.8:pl=1` |
| Green office tubes | `colorchannelmixer=rr=1.05:gg=0.95:bb=1.05`, stronger for a stronger tint |
| Flat, grey, filmed in log | `curves=master='0/0 0.25/0.02 0.5/0.5 0.72/0.96 1/1',hue=s=1.5`; the camera maker's own `.cube` is better |
| Too hard | `curves=master='0/0.02 0.12/0.24 0.5/0.55 0.8/0.8 1/0.97'`; burnt-out white does not come back |

## 4. One look over all

A look is small: seen when switched off, not when switched on. Add it to the match with `--look "…"`; it goes into every `.cube`, and `hero.cube` for the hero.

| Look | For | Chain |
|---|---|---|
| Clean | product, company, lecture | `curves=master='0/0 0.25/0.24 0.6/0.63 1/0.99',vibrance=intensity=0.12` |
| Warm | food, home, customer story | `curves=master='0/0.01 0.25/0.23 0.75/0.79 1/0.98',colortemperature=temperature=5600:mix=0.7:pl=1` |
| Film | drama, brand film | `curves=master='0/0.035 0.2/0.17 0.5/0.5 0.8/0.83 1/0.965',colorbalance=rs=-.03:bs=.02:rh=.03:bh=-.04,hue=s=0.9` |
| Cold | night, technology, tension | `curves=master='0/0 0.25/0.21 0.75/0.77 1/0.98',colortemperature=temperature=7400:mix=0.7:pl=1,hue=s=0.85` |
| Soft | beauty, wedding, memory | `curves=master='0/0.05 0.25/0.29 0.75/0.8 1/0.98',colortemperature=temperature=6100:mix=0.6:pl=1,hue=s=0.92` |

Skin stays skin in all of them. When a look turns a face orange or grey, halve its numbers. No second look on top in the editor.

## 5. Into the film

| Where | How |
|---|---|
| `ffmpeg` | `ffmpeg -i clips/01-a.mp4 -vf "lut3d=file=grade/01-a.cube:interp=tetrahedral,scale=out_color_matrix=bt709:out_range=tv,format=yuv420p" -colorspace bt709 -color_primaries bt709 -color_trc bt709 -c:v libx264 -crf 16 -c:a copy clips/01-a-graded.mp4` |
| `cut.py` | column `색` of the paper edit |
| FilmCraft | the line below, for every clip, with full paths |
| Final Cut Pro | select the clip, Effects browser: double-click **Custom LUT**, in the Video inspector **LUT > Choose Custom LUT**, input and output both Rec. 709 |
| Premiere Pro | effect **Lumetri Color**, Basic Correction, **Input LUT > Browse**, in the Effect Controls or Properties panel |

```jsonl
{"id":"lumetri.setInputLut","params":{"clip":14,"path":"/Users/me/Movies/launch/grade/01-a.cube"}}
{"id":"effects.setParam","params":{"clip":14,"effect":"lumetri","param":"exposure","value":0.2}}
```

The second line is for small corrections afterwards (`exposure`, `temperature`, `saturation`). The first `.cube` line takes a clip number of its own, so write these lines after the last `timeline.place`. Clips graded with ffmpeg go into the editor as they are. The menus of Final Cut Pro and Premiere Pro follow Apple's and Adobe's guides and were not tried here.
