# 3D previs: plain shapes, exact camera

Block the film in Blender before a credit is spent. Then the video model gets the clip and follows its camera, its cuts and its timing, while the look comes from the reference pictures and the acting from your words.

**The shapes are as plain as possible, the camera is as exact as possible.** People are coloured capsules whose head is pale on the side of the face, things are single boxes and cylinders, cars have a pale front and a red rear. That is on purpose: what the previs shows in detail the model tends to copy, and what it leaves open the model invents.

| The previs fixes | The model is free to create |
|---|---|
| lens, angle, height, distance, every camera move and its speed | gestures, acting, faces, how somebody sits or runs |
| length of shots, cuts | light, weather, materials, style |
| who is where, which way they face and move, how large in the picture | everything the shapes stand for |

So never build arms, props in detail or furniture with legs. Write what people do and feel into the shot's words (`en`), for example "takes a sip, stops, frowns".

**One main camera move per shot, two at most**, each with an exact distance, speed and easing. Variety comes from one shot to the next. Three or more moves in a few seconds is where video models smear; the kit mentions it and still does what you ask.

**Use it** for several people, a moving camera, several cuts, exact product moves, or a film that costs real credits. **Skip it** for one simple shot, a talking head, or a clip made from the user's photo: write the prompt and go.

## 1. Blender on the user's computer

Blender runs on the connected computer (`exec` with `host: "node"`), not in your workspace. No computer connected: plan with the text run in step 3, which needs no Blender, and make the clips from a first picture that Image Studio draws from the references and the camera line of the shot.

Look for it first:

| Computer | Where | Program |
|---|---|---|
| Mac | `ls -d /Applications/Blender*.app ~/Applications/Blender*.app` | `…/Blender.app/Contents/MacOS/Blender` |
| Windows | `dir /s /b "%LOCALAPPDATA%\Programs\Blender\blender.exe" "C:\Program Files\Blender Foundation\blender.exe"` | that `blender.exe` |
| Linux | `command -v blender; ls ~/.local/share/blender-app/blender` | that `blender` |

Missing or older than 4.5: install the newest one for this user, which needs no administrator password. It is free, about 400 MB. Tell the user in one line, start it in the background, and write the scene meanwhile. In your workspace, get the addresses of the newest files:

```bash
U=https://download.blender.org/release; D=$(curl -s $U/ | grep -o 'Blender[0-9.]*/' | sort -Vu | tail -1)
for f in macos-arm64.dmg windows-x64.zip linux-x64.tar.xz; do echo "$U/$D$(curl -s $U/$D | grep -o "blender-[0-9.]*-$f" | sort -Vu | tail -1)"; done
```

On the computer, with the matching address:

```bash
# Mac
curl -fL -o /tmp/blender.dmg "ADDRESS" && mkdir -p ~/Applications && hdiutil attach -nobrowse -mountpoint /tmp/blender-dmg /tmp/blender.dmg && cp -R /tmp/blender-dmg/Blender.app ~/Applications/ && hdiutil detach /tmp/blender-dmg && rm /tmp/blender.dmg
# Linux
mkdir -p ~/.local/share/blender-app && curl -fL "ADDRESS" | tar -xJ --strip-components 1 -C ~/.local/share/blender-app
```

```bat
rem Windows
mkdir "%LOCALAPPDATA%\Programs\Blender" & curl -fL -o "%TEMP%\blender.zip" "ADDRESS" && tar -xf "%TEMP%\blender.zip" -C "%LOCALAPPDATA%\Programs\Blender" --strip-components 1 && del "%TEMP%\blender.zip"
```

A Mac with an Intel processor (`uname -m` says `x86_64`): Blender 5 no longer runs there. Take the newest `blender-4.5.…-macos-x64.dmg` from `https://download.blender.org/release/Blender4.5/`; the kit works with it.

Check with `<program> --version`. The kit was run with Blender 5.3.1 and 4.5.18 on Linux; the Mac and Windows lines follow the official file names and have not been run yet, so read their output.

## 2. Write the scene

One file, `previs/scene.json` in the film's folder. Start from the closer sample, `examples/tumbler-ad/previs/scene.json` (product, 9:16) or `examples/left-umbrella/previs/scene.json` (three people, 16:9). Metres and seconds; x grows to the east, y to the north, z up.

```json
{
  "title": "두고 간 우산", "aspect": "16:9",
  "medium": "photoreal",
  "style": "Photoreal Korean indie drama, rainy blue dusk, warm light inside …",
  "cast": {"민재": {"en": "MINJAE", "color": "sky", "height": 1.79, "role": "알바생", "words": "Korean man, 22, short messy black hair, navy sweatshirt", "ref": ["refs/minjae-face.png", "refs/minjae-body.png"]}},
  "places": {
    "카페": {"kind": "room", "size": [8, 6, 2.8], "words": "a tiny old cafe …", "ref": "refs/cafe.png",
      "openings": [{"wall": "north", "kind": "window", "x": -1.6}, {"wall": "east", "kind": "door", "x": 1.2}],
      "items": [{"kind": "round table", "name": "창가 탁자", "at": [-1.6, 1.3]}, {"kind": "chair", "name": "의자", "at": [-2.5, 1.3]}]}},
  "props": [{"kind": "folded umbrella", "name": "우산", "color": "red", "words": "a plain red umbrella", "ref": "refs/umbrella.png"}],
  "clips": [[1], [2, 3]],
  "shots": [
    {"seconds": 4, "place": "카페", "what": "민재가 우산을 들고 문으로 뛴다.", "en": "MINJAE grabs the umbrella and runs out, still in his apron.",
     "say": "민재: 손님!", "text": "그날 저녁", "sound ko": "문 종소리", "sound": "door bell",
     "camera": {"on": "민재", "size": "full", "from": "front-left", "lens": 28, "moves": ["watch"]},
     "act": {"민재": [{"at": [0, 0.7], "face": "south", "hold": "우산"}, {"t": 0.5, "to": [3.7, 1.2], "by": 2.0}]}}
  ]
}
```

**`medium`** decides what the prompt lets the shapes become: `photoreal`, `2d animation`, `3d animation`, `claymation`, `illustrated`, or your own words. `style` is the look line that closes every prompt.

**Places:** `room` (size, `walls` and `floor` colours, `openings`, `"light": "day" | "dusk" | "night"`), `street` (runs east-west, 8 m of road, pavements at y ±4 to ±8, plain blocks behind), `open` (bare ground: studio, field, car park). Walls, and blocks that stand in the way, disappear for a camera behind them. Alley, corridor, stairs, rooftop, car, elevator, office, shop, stage: ready blocks in `places.md`.

**Things:** `kind` is one of table, round table, desk, counter, chair, stool, sofa, bench, bed, shelf, fridge, screen, laptop, phone, book, parcel, bag, camera, cup, tumbler, bottle, can, jar, tube, umbrella, folded umbrella, lamp, post, tree, plant, sign, wall, platform, building, car, van, truck, bus, train, bicycle, motorbike, scooter, skateboard, boat, animal, box, cylinder, ball. Each is one plain solid at its real size; anything else is a `box` or `cylinder` with `"size": [length, width, height]`. `at`, `turn` (degrees, 0 faces east), or `"on": "탁자"` with `at` as a small shift. `"front": true` gives a turning product a pale strip.

**What people and things do** (`act`), one step or a list of steps with `"t"` for the second they start:

| Key | Meaning |
|---|---|
| `at`, `to`, `path`, `by` | where it stands, where it goes (a point or a name), over which points, and the second it arrives |
| `pace` | metres a second instead of `by`: walking 1.3, hurrying 2, running 3.5 to 5. With `pace` a shorter shot covers less ground; with `by` or without it the same way is run faster |
| `face` | a name, `"south"`, or degrees; walkers face their way by themselves; `"sideways": true` keeps `face` while moving |
| `as` | `stand`, `sit`, `low`, `lie`: only the height of the capsule |
| `on`, `in` | on a chair, bed, board or bicycle; in a car with `"seat": "driver"`, `passenger`, `back-left`, `back-right` |
| `hold` | carries a thing along; `null` lets go; it stays with them into the next shot |
| `turn`, `tilt` | things only: degrees it turns during the step, for product moves; to place it at an angle use `face` |
| `null` instead of a step | leaves the scene |

Everybody stays where the last shot of that place left them, so a shot names only what changes.

**Clips** say which neighbouring shots a model makes in one go; without them every shot is its own clip. Many models start at 4 seconds and count whole seconds: join short shots, let each clip add up to a whole number, and make a shorter one at 4 seconds and cut it in the edit.

**Also useful in a shot:** `"text at": "upper" | "center" | "lower"` for the on-screen words and `"text time": [1.0, 3.0]` for the seconds they are on, `"frames at": [0, 1.2, 2.5]` for the seconds the storyboard shows, `"cross": true` when the line is crossed on purpose. In the scene: `"pixels": 1280` for the longer side.

**The camera** has its own page, `camera.md`: read it now.

Other film words ("push in", "orbit", "crane", "close-up") and small slips are understood; the kit says in a line that starts with `참고:` how it read them. What it cannot guess (a name that does not exist, a shot without a length) comes as lines that start with `STOP:`, all of them at once.

## 3. Render and look

Try the scene in your workspace first. It takes a second, needs no Blender, and prints hints (somebody out of the picture or hidden, the line crossed, a line too long for its shot). They are advice.

The same run brings the tables of `project.md` up to the scene: shots, clips, edit order, cast. What people wrote in them (model, tries, choice, credits, state, extra columns) stays, and a clip whose shot changed after it was made gets "프리비즈 바뀜, 다시 확인". So after every change of `scene.json` run this line once in the workspace. It works for `films/<name>/previs/scene.json` next to `films/<name>/project.md`.

```bash
cd /workspace/films/umbrella && python3 <skill folder>/previs/previs.py previs/scene.json previs/out
```

Then send `previs.py` and `scene.json` to the computer ("Move files" in `SKILL.md`) and render there, storyboard first:

```bash
"<program>" -b --factory-startup -P previs.py -- scene.json out --board          # storyboard and floor plan, under a minute
nohup "<program>" -b --factory-startup -P previs.py -- scene.json out > previs.log 2>&1 &   # everything
"<program>" -b --factory-startup -P previs.py -- scene.json out --shots 2,5      # only these shots again, the others are kept
```

On Windows start the long one with `start /b "" "<program>" -b … > previs.log 2>&1`. Without a graphics card it makes about 3 frames a second, with one many times that.

| In `out/` | For |
|---|---|
| `storyboard-1.png` …, `floorplan-1.png` … | the user: shots with their camera numbers and arrows, and every camera of a place from above |
| `previs-notes.mp4` | the user: the film with names, on-screen words and running camera numbers |
| `clips/04-05.mp4`, `prompts.md` | the video model: one clip and one finished prompt per generation, with its number of characters and pictures; `prompts-short.md` for a model that takes less text |
| `frames/04-first.jpg`, `04-last.jpg` | Image Studio, when a clip has to start from a picture |
| `project-tables.md` | the same tables as in `project.md`, for a page that has none yet |
| `hints.txt`, `previs.blend` | you; the user, who can open the scene in Blender and press play |

Fetch them back, open every page at full size and be the director: is each shot clear without words? Do neighbours differ in size or angle? Does the eye know where to look? Change the scene, render that shot again. Then show the user storyboard and `previs-notes.mp4` together with the reference pictures. That is the one good moment to change things for free. When the user already said to go ahead, show them and carry on.

To hear it with the voices, lay the spoken lines under the notes clip at their shot starts (shot 8 starts at 25.0 s, its line half a second later):

```bash
ffmpeg -v error -y -i previs/out/previs-notes.mp4 -i sound/line-08.mp3 -i sound/line-09.mp3 -filter_complex "[1]adelay=25500:all=1[a];[2]adelay=29400:all=1[b];[a][b]amix=2:normalize=0[s]" -map 0:v -map "[s]" -c:v copy -c:a aac animatic.mp4
```

Watching along: `"<program>" out/previs.blend` opens it on the user's screen, `remote_computer` shows you the same.

## 4. Change one thing

| The user says | Change in `scene.json` |
|---|---|
| 조금 더 낮게 / 높게 | `"height": 1.6` → `1.1` |
| 아래에서 올려다보게 | `"angle": 14` (plus looks up) |
| 더 가까이 / 멀리 | `"size": "medium"` → `"medium close"`, or `"distance"` in metres |
| 더 망원으로, 배경을 흐리게 | `"lens": 40` → `85`; add `"f": 2` |
| 옆에서 | `"from": 38` → `90` |
| 왼쪽에 여백을 | `"frame": "right"` |
| 더 천천히 다가가 | the move's `"by": 1.2` → `0.6`, or a longer shot |
| 끝에서 1초 멈춰 | give the move `"for"`: shot length minus 1, and add `"hold"` after it |
| 툭 하고 멈추게 / 부드럽게 멈추게 | `"ease": "snap"` / `"soft"` |
| 덜 흔들리게 | `"mount": "handheld"` → `"gimbal"`, or leave it out |
| 컷을 더 짧게 | `"seconds"`; people who walk or run need `"pace"` so they do not speed up |

Then run it in the workspace for `project.md` and the hints, and render that shot: `--shots 4`.

## 5. Hand the clip to a video model

`prompts.md` has one finished prompt per clip: what `@video1` is for, which capsule is who, the camera second by second, who is where, the acting from your words, the spoken line, the locks, the style. Attach the clip and the pictures in the order it names. That order is by importance: faces, products, places, then full bodies. A model that takes fewer pictures: leave out from the end, and delete those numbers from the text. Read it once and improve the `en` sentences in the scene rather than the prompt, so the next run keeps them.

Which models take a reference video, how many pictures, how long, and how they name them (`@video1`, `<<<video_1>>>`, a role) changes often: look it up, with `models_explore` for Higgsfield or `video_generate` `action: "list"` (`maxInputVideos`, `modes=…videoToVideo`). With `video_generate`:

```text
video: previs/out/clips/08.mp4      videoRoles: ["reference_video"]
images: refs in the order of the prompt   imageRoles: ["reference_image", …]
durationSeconds, aspectRatio: from the clip   resolution: the lowest for a first try
```

**No reference video** in the model, or no previs: ask Image Studio for a first picture (and a last one, when the model takes it) from `previs/out/frames/<shot>-first.jpg`: "Turn this rough blocking into a finished film frame. Keep the framing, the positions, the sizes and the camera angle; the lime capsule is the woman of picture 2 …". Give it as `first_frame`, and use the camera lines and the acting from `prompts.md` without the sentences about `@video1`.

## 6. Compare, then keep or repeat

```bash
bash <skill folder>/scripts/compare_takes.sh compare/08 previs/out/clips/08.mp4 clips/08-a.mp4 clips/08-b.mp4
```

Open `compare.png` (the same seconds, one row per file) and play `compare.mp4`. Take a try that has the right people in the right places, the camera's direction and end framing, the cut within a few frames, and real faces and hands. A slightly different path is fine when the shot is better for it. Repeat only the clip that failed, and change one thing:

| What you see | Change |
|---|---|
| Somebody extra, or a twin | they are too small or half hidden in the previs: come closer; repeat "Exactly two people" |
| Somebody vanishes | their place is missing at that second: give them a step or a clearer spot; shorten the clip |
| A pale half of a face, two-coloured heads | repeat "The pale side of each head is only a sign for where the face is"; a clear face picture first |
| Capsules, flat colours or a doll look | fewer words about shapes, better reference pictures; say what the capsule *is* first |
| Stiff acting | the `en` sentence says where, not what they feel: write the action, the reaction and the breath |
| Camera drifts or adds a move | one move only; "one continuous take, no other camera movement"; shorter clip |
| The move is too weak or too strong | double or halve `by` in the scene |
| Two shots melted into one | make both at least 1.5 s, or make them as separate clips |
| Car runs backwards | attach a front and a rear picture; keep the car's ends in the picture |
| Thing in the wrong hand, or two of them | "only ever with MINJAE" is in the prompt; hold it from the first second |
| Product looks different | shorter clip, larger product, its own pictures from front and back; for a still product shot composite the real photo |

**Same previs, another film:** new cast, new clothes, animation instead of film, or the other season need only new pictures, new fixed words, another `style` line and, for animation, another `medium`. Copy `scene.json` to `scene-2d.json`, change those, and run the kit into `previs/out-2d`; the clips stay the same. What comes out: `examples/left-umbrella/previs/clip-08-2d.md`. Another shape needs `"aspect": "9:16"` and a new look at each framing.

## Try this first on a new account

How closely today's models follow plain shapes has not been measured by us. With the first film on a real account, spend three cheap tries on one shot with two people and one camera move, all at the lowest resolution and with the same pictures and words:

1. **A** the previs clip as it is, plain capsules.
2. **B** the same scene with a little more in it: tables, doors and a car where they matter, still without limbs.
3. **C** no clip, only the text with the camera lines.

Put them next to each other with `compare_takes.sh`. Look at: the end framing, the direction and speed of the move, both people in place, and then which one *acts* best. Write one line into the decisions of `project.md`, such as "Seedance, 12-24: A holds the camera and acts best; B copied the boxes; C drifted to the left", and work that way from then on.
