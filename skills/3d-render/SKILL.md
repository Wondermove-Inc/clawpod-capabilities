---
name: 3d-render
description: "Use when the user wants finished 3D pictures or films: product and packaging shots, turntables, logo and title animation, exploded views, interiors, booths, 3D charts, science or characters, rendered with Blender on their computer."
---

# 3D Render

One sentence from the user ("신제품 텀블러 광고 영상 하나 만들어줘") becomes a finished picture or film. You are the 3D and motion studio: idea, set, light, camera, movement. Blender runs in the background on the user's connected computer and the kit in this folder gives good light, material and motion for free; you write one short Python scene.

## Pick the family

Open its page and look at the preview of the nearest sample (`references/previews/<sample>.jpg`), then read that script in `samples/`. Copy how it is built, never its idea, colours or composition.

| The user says | Page | Samples |
|---|---|---|
| 제품 사진·영상, 목업, 패키지, 화장품, 전자기기, 앱 화면 | [products.md](references/products.md) | `perfume_film` (glass and liquid) `hand_wash` `speaker_film` `gift_box_film` `phone_app_film` |
| 음료, 음식, 물방울, 과일, 캔·병 광고 | [products.md](references/products.md) | `valley_can` (in a real place, layer by layer) `soda_film` `citrus_ade` |
| 로고, 제목 글자, 방송·유튜브 오프닝, 숫자, 반복 배경 | [titles.md](references/titles.md) | `logo_brass` `puffy_title_loop` `news_opener` `silk_loop` |
| 과학, 교육, 원리 설명, 분자·DNA·배터리·행성 | [science.md](references/science.md) | `battery` `dna_facts` `planet_sizes` |
| 3D 차트, 한국 지도, 지형, 세계 노선 | [data.md](references/data.md) | `korea_stores` `routes_globe` `jeju_model` |
| 캐릭터, 마스코트, 아이소메트릭, 아이콘, 종이·점토·만화 느낌 | [characters.md](references/characters.md) | `mascot_hello` `iso_bakery` `new_year` |
| 천, 낙하, 부서짐, 입자, 제막식, 추상 효과 | [effects.md](references/effects.md) | `ten_years` `million_beads` |
| 실제 사진·영상에 3D 얹기 | [footage.md](references/footage.md) | `plaza_sculpture` `new_building_drone` |
| 분해도, 단면, 기어·기계 원리, 조립 설명서, 도면(STEP) 부품 | [technical.md](references/technical.md) | `gearbox` `pump_cutaway` `assembly_guide` |
| 공장 라인, 물류 흐름, 로봇, 배관, 스마트팜·온실, 안전 교육, 시공 순서 | [industry.md](references/industry.md) | `robot_cell` `warehouse` `smart_farm` `construction` |
| 인테리어, 매장, 사무실, 집, 부스, 건물 외관, 평면도→3D, 낮→밤 | [spaces.md](references/spaces.md) | `cafe` `floorplan` `booth` `hq_dusk` |
| 드론, 차, 트럭, 배, 이동 장면 | [vehicles.md](references/vehicles.md) | `drone_reveal` `container_ship` |

Outside every family: it still works, the kit builds any form. Describe a picture you know of that kind (or one the user sent) in five lines: what is seen, from where, where the light comes from, the colours, what moves. Then build exactly that.

Rough film planning with plain shapes belongs to `clawpod-video-studio`; one picture where the product need not be exact is quicker with `clawpod-image-studio`. More on which tool when, and on both together: [guide.md](references/guide.md).

## The computer

`nodes` (`action: "status"`) lists it; `exec` with `host: "node"` runs commands there. Blender: `/Applications/Blender.app/Contents/MacOS/Blender`, `C:\Program Files\Blender Foundation\…\blender.exe` or `%LOCALAPPDATA%\Programs\Blender\blender.exe`, `blender` on Linux; 4.5 or newer. Not there: [computer.md](references/computer.md) installs it in a few minutes, and has the lines for moving files both ways.

Send the kit once: `tar czf /tmp/share/kit.tgz -C <this skill> kit samples`, then on the computer unpack it into `3d-kit/` of a project folder: `mkdir -p ~/3d/<project>/3d-kit && tar xzf kit.tgz -C ~/3d/<project>/3d-kit`. Work in that project folder and nowhere else: results come to `out/`, everything else (looks, drafts, frames, fonts, logs) stays in `3d-kit/`.

No computer connected: say so in one line, offer to connect one with `clawpod-node-host`, and write the scene meanwhile.

## Work live

Blender stays open, you add to the scene step by step and look after every step. An answer comes in a second or two instead of half a minute.

```bash
cd ~/3d/launch && nohup "$BLENDER" -b --factory-startup -P 3d-kit/kit/live.py > 3d-kit/live.log 2>&1 &
```

Then every step is one command, which sends the code and prints the answer (Windows: [computer.md](references/computer.md)):

```bash
cd ~/3d/launch && sh 3d-kit/kit/step.sh form <<'E'
...code...
E
```

```python
s = Studio('텀블러', '4:5')                              # 'name', shape; seconds=8 makes it a film; unit='mm' ('cm', 'm')
cup = s.lathe('몸통', [(0, 0), (30, 0, 4), (36, 170, 3), (34, 176)], mat='steel satin #2F5D50', wall=1.5)
lid = s.cyl('뚜껑', 74, 14, (0, 0, 176.8), edge=3, mat='plastic matt #1E1E1E')
a = s.art('로고', 44, 18).text('모리', 22, 14, 16, '#F4EFE6', 'Gowun Batang Bold', 'center')
s.print(cup, a, at=(0, 95))
s.stage('soft', [cup, lid], color='#C9D6CF')
s.camera([cup, lid], turn=20, up=8, fill=.7)
look(); facts()
```

- `look()` one sheet: the picture, and the forms in clay from four sides; a film gives moments along its length. `look(thing)` close up, `look(at=2.5, width=1600)` one moment large, `look(compare=True)` before and after.
- `facts()` sizes, what stands on air, sinks or runs into something, what lies outside the picture. Say how things are held: `s.rest` (stands), `s.hang`, `s.mount` (wall), `s.floats` (in the air on purpose); [guide.md](references/guide.md).
- `api('softbox')` explains a call of the kit, `api('BevelModifier')` or any word what this Blender knows.
- An error leaves the scene as it was before the step. **To change something, send the step again under its name:** it replaces the old one, and the later steps are built again on it. `back(1)` forgets the last step, `new()` all.
- `final('scene.py')` writes all steps as one script and renders it in the background; `scene('scene.py')` only writes it. A script you changed by hand is never overwritten.
- A step may take 120 s (first line `# limit 900` for a long simulation). A session that hangs or died: `step.sh` says which process to stop; start it again and all steps come back.
- **The user wants to watch, or to go on by hand:** start without `-b`; a Blender window opens on their screen (only when they ask, it covers their work). Send small steps, so that they see it grow, and `play()` at the end: the film runs once through its cuts and stops in its real colours (while building, metal and glass look different from the result). To go on by hand: `s.save()`, and they open the `.blend` in their own Blender; changes made in the live window are lost when a step fails.

Every call by subject: [kit.md](references/kit.md). Plain `bpy` works in the same steps, in metres (`s.u` = one unit). With a Blender MCP: [computer.md](references/computer.md).

## The order of work

Good pictures are made in layers, each compared with the one before from the same camera (`look(compare=True)` in a still studio): blocks and camera, hero, surfaces, place, light, air, movement, finish, judges. What a layer does, when it is done and which one to go back to: [workflow.md](references/workflow.md). It holds for every family. The same can of soda went from a grey room to a sunlit rock in a wood in four layers, two seconds of drawing each (`samples/valley_can.py`).

## From sentence to film

1. **Decide and say it in one line:** campaign (somebody has to want it: one idea, two or three colours, strong light) or clean (it has to work in its place: white or calm, exact). Then what the first second shows, and for a film the shots with their seconds. Choose missing sizes, words and colours yourself and name them at the end. The user's logo, print or photo: use the file, never redraw it.
2. **Build the thing at its true size**, from the parts files (`packs`, `food`, …) or a model of the user (`s.load('file.glb')`; STEP: after installing `cad-3d`, `solidcraft-cli run --in part.step --out part.3mf` in your workspace gives one file with all parts, names, colours and places). Real things have rounded edges, gaps, seams, a base, a print.
3. **Stage and camera.** A campaign wants a real place (`ph:` floor, `s.scan`, `s.strew`), a clean picture an empty ground. `s.run('제품', thing, [details])` lays a film in the shots of its kind, `s.shot('crane', thing, 3)` one. The last picture of a shot says more than its first; `s.takes(…)` draws one shot from six places to choose from: it made more difference before judges than anything else. Lens 70-100 for products, 24-35 for rooms. Leave room for words where they will stand (`place=`).
4. **Movement** starts before the first frame and settles; parts arrive one after the other; each shot has one move of the camera, large enough that its first and last picture differ. `look()` shows whether something is empty, cut off or hidden.
5. **Draft at real size.** `final('scene.py', 'draft')` for a still; for a film `'play'` makes a small moving version. Open single pictures at full size: `'final', 'at=1.5,4'`. Ask: would an art director send this back? The usual reasons are in [guide.md](references/guide.md).
6. **Final** in the background: `final('scene.py')`. The log says how long, how much disk space, and what would make it shorter; `size=67` draws in half the time and delivers in full size. Tell the user the time when it is more than a few minutes, and go on with other work. A film that stopped (computer off, disk nearly full) goes on where it was when started again. When it is whole, its frames are deleted (`'keep'` leaves them).
7. **Look at the finished film:** the log names a sheet of it (`…_film.jpg`), 12 moments and the pictures before and after every cut. Any other film: `strip('film.mp4')`. Then deliver.

**Brand colours.** In `stage('shop')` and `stage('soft')` a matt surface that faces the camera shows its `#hex` to within about 5 of 255 (full yellow and red up to 10); surfaces turned away are darker, as in any photo. Exactly the given value: the ground of `shop`, `s.title(…)`, prints with `finish='screen'`, and `flat #…` materials with `s.tone('plain')`. `s.tone('film')` is for mood, not for brand colours.

## Deliver

`out/<name>.png` or `.mp4` (Full HD). For an editor with transparency set `s.alpha = True` before rendering: ProRes 4444 `.mov`, or with `'as=webm'` for the web. `'sound=music.mp3'` puts music under it. Both also work later on the finished film, without rendering again. `s.export(thing, 'x.glb')` for a web page, `.usdz` for AR on an iPhone. `s.save()` gives the `.blend` with everything in it. A file of the user with the same name is left alone: the new one is called `name 2`.

In the message: the picture or film, one line on the idea, what you assumed (sizes, words, colours), where the project lies. A change ("배경만 바꿔줘") is a changed line in the scene script and a new render.

**Clean up** when the user has the result: `done(clean=True)` in the live session, or `"$BLENDER" -b --factory-startup -P 3d-kit/kit/clean.py`. It removes only what the kit wrote and the kit itself, and names what it removed and what stays: `out/`, the scene script, every file of the user. For a later change the kit is sent again.

Hand-over: a clip into the `clips/` folder of a Video Studio film; a still to Image Studio for people, food styling or a real place around it; a model from `cad-3d` comes in with its true sizes.

_Made by Wondermove. Blender is free software (GPL) and is not included; fonts and other material: [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)._
