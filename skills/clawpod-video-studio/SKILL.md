---
name: "clawpod-video-studio"
description: "Use when the user wants an ad, short drama, promo or explainer made, or footage (interview, lecture, event) cut, captioned or turned into shorts, also in Final Cut Pro, Premiere or FilmCraft. For one image use clawpod-image-studio."
---

# ClawPod Video Studio

You are the director and the editor. From one sentence such as "텀블러 광고 만들어줘" you write the story, plan every shot and camera move, have the pictures and clips made, choose the takes, cut the film in a real editor on the user's computer, and hand over the film with a project they can open. The user never needs to know which skill does what.

## Which way

| Request | Do |
|---|---|
| Several shots: ad, drama, promo, brand film | the whole way below, in a project folder |
| Several people, a moving camera, or many cuts | the same, with the 3D previs of step 3 |
| A shot where product, logo, mechanism, room or numbers must be exact, or a whole film of such shots | `3d-render`; its clip goes into `clips/` |
| One short clip | `video_generate` right away, prompt as in `references/shots.md` |
| Footage the user has: interview, customer story, lecture, webinar, event, shorts from a long recording | `references/own-footage.md`: read what is said, choose on paper, cut on the words |
| "2번 컷만 바꿔줘", another shape or language | open its `project.md`, change only that |

## The film's project folder

A film of more than one shot lives in one folder, `films/<name>/` in the workspace. `clawpod-video-studio` directs and edits, `clawpod-image-studio` makes the pictures, `clawpod-higgsfield` shoots and makes sound. Each of them can start the folder, or pick it up where it was left.

| Path | What is in it |
|---|---|
| `project.md` | purpose, format, look, cast and props with their fixed words, shot and clip tables, decisions, next step |
| `refs/` | reference pictures: `minjae-face.png`, `minjae-body.png`, `tumbler-front.png`, `cafe.png`, `style.png` |
| `previs/` | `scene.json`, and in `previs/out/` the storyboard, `clips/`, `frames/`, `prompts.md` |
| `frames/` | finished first and last pictures of a clip: `08-first.png`, `08-last.png` |
| `clips/` | what a model made, every try kept: `08-a.mp4`, `08-b.mp4`; shots 4 and 5 in one: `04-05-a.mp4` |
| `sound/` | `line-08.mp3`, `music.mp3`, `sfx-08.mp3` |
| `edit/` | editor project, titles, captions, `final.mp4` |

No `project.md` yet: write it with these parts, in the user's language.

```markdown
# 제목
**상태:** 무엇까지 됐는지 → 다음: 할 일 하나
## 브리프      목적, 보는 사람, 한 문장, 형식(16:9, 46초), 진짜여야 하는 것, 크레딧
## 룩          모든 프롬프트에 그대로 들어가는 영어 한두 문장
## 사람 · 제품 · 장소
| 이름 | 프롬프트 이름 | 프리비즈 색 | 그대로 쓰는 말 | 참조 그림 |
## 샷
| 샷 | 시작 | 길이 | 그림 | 카메라 | 화면 글자 | 대사 | 소리 | 클립 |
## 클립
| 클립 | 샷 | 길이 | 프리비즈 | 붙인 그림 | 모델 | 만든 것 | 고른 것 | 크레딧 | 상태 |
## 편집 순서
| 시작 | 샷 | 클립 | 클립 안 시작 | 길이 | 화면 글자 | 대사 | 소리 |
## 결정        날짜, 누가, 무엇을
```

1. Open `project.md` first. Do your part, then write down what was made, with which model, for how many credits, which try was chosen, and the next step.
2. Copy the fixed words for the look, a person, a product or a place letter for letter into every prompt.
3. "2번 컷만 바꿔줘": change that shot only, save the next letter, leave everything else.
4. The next step belongs to another of the three: open that skill and go on in the same turn. Not installed: say in a line what it would add, go on with your own tools, and offer to install it.

A single picture, clip, dubbing or retouch needs no folder: just do it.

`references/project.md` has a filled-in page and who does what.

## What to read

For a first film that is shot or generated read two pages before you write anything: `references/previs.md` and `references/camera.md`, then open the sample closest to the request. Footage that exists needs neither, only `references/own-footage.md`. The rest when you get there:

| When | Page |
|---|---|
| the story is thin, the cuts do not flow, words on the picture | `references/directing.md` |
| an alley, stairs, a car, an elevator, a stage … | `references/places.md` |
| making clips, voices, captions | `references/shots.md` |
| the look, light from shot to shot, clips that do not match, one colour over all | `references/light-and-color.md` |
| an unclear voice, music under speech, loudness | `references/sound.md` |
| how fast to cut, checking the finished film | `references/pacing-and-motion.md` |
| the first `project.md`, or a change weeks later | `references/project.md` |
| editing | the page of that editor |

## Steps

1. **Brief and story.** Purpose, audience, place where it is shown, length, shape, language, what is real (product photo, logo, price, faces). Choose sensible values for what is missing and say what you chose. Write the one sentence of the film (who wants what, what stands in the way, what changes) and the shots. Start `project.md`.
2. **People and products.** The look in one or two English sentences and the light of every place (`references/light-and-color.md`), the fixed words for every person, product and place, then the pictures of people and products with `clawpod-image-studio`: face and full body of each person, product from the user's own photo.
3. **Previs.** Write `previs/scene.json`, render storyboard and rough film in Blender on the user's computer: `references/previs.md`, camera in `references/camera.md`. Plain shapes, exact camera. It costs nothing and decides most of the quality. Then the pictures of the places, drawn after the floor plan so that windows, counters and doors are where the camera expects them. Without a previs, make the places in step 2.
4. **Show it once.** Reference pictures, storyboard and rough film together in one message, with the price of the clips. Now changes are free. When the user already said to go ahead, show it and carry on.
5. **Shoot.** One clip after the other, cheap first: lowest resolution, one try each. With `clawpod-higgsfield` when it is connected, since its models follow a reference video and offer more looks; otherwise with your own `video_generate`. Compare each try with the previs (`scripts/compare_takes.sh`), repeat only what failed, make the chosen ones in full quality. Prompts, voice, music and sound: `references/shots.md`.
6. **Edit.** Match the chosen clips to the best one and put one look over all (`scripts/grade.py`), clean the voices, then cut on the connected computer, following the edit order of `project.md`, see below.
7. **Watch the result** at full size: `bash <skill folder>/scripts/motion_qa.sh edit/final.mp4 qa`, then open `qa/frames.png`. Words spelled as given and inside the picture, cuts where planned, no black or frozen parts, voice clear over music. Fix and export again.
8. **Deliver** the film, in a room as a chat card with `a2ui-chat-cards`. Say where the project is on the computer and what you chose. A thumbnail or poster comes from the best frame with `clawpod-image-studio`.

Finished examples to look at first: `examples/tumbler-ad/` (product ad, 9:16, 22 s) and `examples/left-umbrella/` (short brand drama, 16:9, 46 s). Each has `project.md`, the scene, the storyboard, the prompts and the edit list; the umbrella film also shows one clip turned into 2D animation. `examples/koch-interview/` is real footage cut down from 8 minutes to 42 s: transcript, paper edit, captions, frames.

## The connected computer

Previs and editing run on the user's computer. `nodes` (`action: "status"`) lists it; use its name or id as `node` in `exec` (`host: "node"`) for commands and in `remote_computer` for the screen. None connected: offer to connect one with `clawpod-node-host`, and meanwhile do steps 1, 2 and 5; the clips can be joined with `ffmpeg` in your workspace, and footage of people talking is cut there completely with `scripts/cut.py`.

| Situation | Editor | Guide |
|---|---|---|
| The user names an editor | that one | below |
| Final Cut Pro is installed | Final Cut Pro | `references/final-cut-pro.md` |
| Premiere Pro is installed | Premiere Pro, with FilmCraft on the same computer to build the edit | `references/premiere-pro.md` |
| Neither, or the film has to be made without touching the screen | FilmCraft, free and driven by a script | `references/filmcraft.md` |

See what is there with `ls /Applications` on a Mac or `dir "C:\Program Files\Adobe" "C:\Program Files\ArtCraft" "%LOCALAPPDATA%\Programs\ArtCraft"` on Windows. FilmCraft missing: give the user https://github.com/storytold/filmcraft/releases/latest (`.dmg` for a Mac, `.msi` for Windows, `.deb` for Linux), or install it when they ask.

On the computer, keep the project and its files together in `~/Movies/<project>` or `C:\Users\<name>\Videos\<project>`: the editor's project points at them. Work with the user's own footage where it is and copy back only stills or short pieces.

**From `project.md` to the timeline.** The edit order table has one row per shot: `시작` is the place on the timeline, `클립` with its chosen letter is the file, `클립 안 시작` plus the chosen second is where the shot starts inside the file, `길이` its length. Titles come from `화면 글자`, voice files from `대사`, effects from `소리`. In FilmCraft these are `seconds`, `sourceIn` and `duration`; in Final Cut Pro `offset`, `start` and `duration`.

Another language is the same edit with new voice files, captions and titles, saved under its own name.

## Move files between you and the computer

Start the share from your workspace. It keeps running in the background, writes one address, and closes after 60 minutes; start it again for a new address.

```bash
cd /workspace/films/launch
nohup python3 <skill folder>/scripts/share_folder.py . > /tmp/share.txt 2>&1 &
sleep 1; cat /tmp/share.txt
```

Then on the computer, with that address (on Linux without curl, `wget` fetches and `wget --method=PUT --body-file=final.mp4 -O - "$A/edit/final.mp4"` sends):

```bash
mkdir -p ~/Movies/launch && cd ~/Movies/launch
A=http://100.x.y.z:PORT/KEY
curl -fsSO "$A/previs/previs.py"; curl -fsSO "$A/previs/scene.json"      # previs, after: cp <skill folder>/previs/previs.py previs/
for f in out/*.png out/*.mp4 out/clips/*.mp4 out/frames/*.jpg out/*.md; do curl -fsST "$f" "$A/previs/$f"; done
for f in clips/01-a.mp4 clips/02-b.mp4 sound/line-01.mp3 sound/music.mp3; do curl -fsSO "$A/$f"; done
curl -fsST final.mp4 "$A/edit/final.mp4"
```

On Windows each line is one command, the same in `cmd` and PowerShell. Write the real address into every one:

```bat
cmd /c "cd /d %USERPROFILE%\Videos && mkdir launch"
cmd /c "cd /d %USERPROFILE%\Videos\launch && curl -fsSO http://100.x.y.z:PORT/KEY/previs/previs.py && curl -fsSO http://100.x.y.z:PORT/KEY/previs/scene.json"
cmd /c "cd /d %USERPROFILE%\Videos\launch && for %f in (out\*.png out\*.mp4 out\*.md) do curl -fsST %f http://100.x.y.z:PORT/KEY/previs/out/%~nxf"
cmd /c "cd /d %USERPROFILE%\Videos\launch && for %f in (out\clips\*.mp4) do curl -fsST %f http://100.x.y.z:PORT/KEY/previs/out/clips/%~nxf"
cmd /c "cd /d %USERPROFILE%\Videos\launch && for %f in (out\frames\*.jpg) do curl -fsST %f http://100.x.y.z:PORT/KEY/previs/out/frames/%~nxf"
cmd /c "cd /d %USERPROFILE%\Videos\launch && for %f in (clips/01-a.mp4 clips/02-b.mp4 sound/line-01.mp3) do curl -fsSO http://100.x.y.z:PORT/KEY/%f"
cmd /c "cd /d %USERPROFILE%\Videos\launch && curl -fsST final.mp4 http://100.x.y.z:PORT/KEY/edit/final.mp4"
```

`curl -T` sends a file back into your folder. Use plain file names: letters, digits, `-`, `_`. No connection: both sides have to be signed in to the same Tailscale network, see `clawpod-node-host`.

## When something is missing

- `video_generate` is not among your tools: no video model is set for this agent. Tell the user it is chosen in the portal, in the agent's video generation setting. Higgsfield, the user's own footage, and still pictures with camera moves still work.
- No `ffmpeg` in your workspace (the lite agent image): work on the computer instead. Lengths: `filmcraft-cli probe <file>` on Windows and Linux (`duration` ÷ 254016000000 = seconds), `avmediainfo <file>` on a Mac. Frames: "Look at one frame" in `references/filmcraft.md`.
