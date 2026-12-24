# FilmCraft

FilmCraft builds the whole film from a script, without touching the screen. Every block below was run with FilmCraft 0.21.1; an 18-second film with titles and captions takes about 15 seconds to build and export.

Keep one script, `edit.jsonl`, for the film. To change something, change the script and run it again: it builds the project from the start, so the numbers in it stay the same.

## Run a script

| Computer | Command |
|---|---|
| Mac | `"/Applications/ClawPod Node.app/Contents/Resources/runtime/bin/node" filmcraft_app_run.mjs edit.jsonl` |
| Windows | `cd /d "%LOCALAPPDATA%\Programs\ArtCraft\FilmCraft" && filmcraft-cli run C:\Users\me\Videos\launch\edit.jsonl` (installed for everyone: `C:\Program Files\ArtCraft\FilmCraft`) |
| Linux | `filmcraft-cli run edit.jsonl` |

On a Mac, send `scripts/filmcraft_app_run.mjs` along with the clips: it opens the installed app, runs the script in it, and closes it again. No output after a minute: look at the screen with `remote_computer`, a window may be waiting for an answer. `--compact` before `run` gives one line per command on Windows and Linux.

Each line prints its result. The run stops at the first line that fails and says why. For a long film, run the command in the background and read its output later.

## From the shot table

Each row of the edit order in `project.md` is one `timeline.place` line: `시작` → `seconds`, the clip with its chosen letter → `item`, `클립 안 시작` plus the chosen second → `sourceIn`, `길이` → `duration`. `화면 글자` becomes a `graphics.newText` at that time, a voice file goes on `A2` where its shot starts. A finished script made this way: `examples/tumbler-ad/edit/edit.jsonl`.

## From a paper edit

Footage cut with `own-footage.md`: small copies here, the originals on the user's computer.

```bash
python3 <skill folder>/scripts/cut.py film paper.md out --no-film --media "C:/Users/me/Videos/talk"
```

When the copy is smaller, a column `크기` in the file table holds the original's size (`3840x2160`). The folder there looks like the film's folder here: `raw/`, `sound/`, `grade/`, and `captions.srt` beside them. Run `out/edit.jsonl`: the same cut, frame, sound, colours, titles and captions, in a project the user can go on with.

For Final Cut Pro or Premiere Pro put `{"id":"file.exportFcpxml","params":{"path":"…/film.fcpxml"}}` or `file.exportFcp7Xml` (`film.xml`) before the last line and open that file there. Cuts, sizes and levels come along; names, titles and colours do not: write the titles again, put the `.cube` files on the clips (`light-and-color.md`), import `captions.srt`.

## A complete film

A script has one command per line, with full paths (on Windows `C:/Users/me/Videos/launch/cut1.mp4`).

```jsonl
{"id":"file.newSequence","params":{"name":"Launch","width":1080,"height":1920,"fps":24,"video":3,"audio":3}}
{"id":"file.import","params":{"paths":["/Users/me/Movies/launch/cut1.mp4","/Users/me/Movies/launch/cut2.mp4","/Users/me/Movies/launch/cut3.mp4","/Users/me/Movies/launch/voice.mp3","/Users/me/Movies/launch/music.mp3"]}}
{"id":"timeline.place","params":{"item":8,"track":"V1","seconds":0,"sourceIn":{"seconds":1},"duration":{"seconds":2.5}}}
{"id":"timeline.place","params":{"item":9,"track":"V1","seconds":2.5,"sourceIn":{"seconds":1},"duration":{"seconds":3}}}
{"id":"timeline.place","params":{"item":10,"track":"V1","seconds":5.5,"sourceIn":{"seconds":2},"duration":{"seconds":3}}}
{"id":"timeline.place","params":{"item":11,"track":"A2","seconds":0.5}}
{"id":"timeline.place","params":{"item":12,"track":"A3","seconds":0,"duration":{"seconds":8.5}}}
{"id":"clip.fillFrame","params":{"clips":[14,17,20]}}
{"id":"sequence.applyVideoTransition","params":{"clip":17,"edge":"out","effect":"cross_dissolve","frames":10}}
{"id":"playhead.set","params":{"seconds":0.2}}
{"id":"graphics.newText","params":{"text":"오늘도 야근?","position":[540,400],"size":104,"font":"Apple SD Gothic Neo","fontStyle":"Heavy","seconds":2,"track":1,"newClip":true}}
{"id":"graphics.set","params":{"props":{"align":"center","fill_color":"#FFFFFF","stroke":true,"stroke_color":"#0B1B2B","stroke_width":8,"shadow":true,"shadow_opacity":60,"shadow_blur":24}}}
{"id":"playhead.set","params":{"seconds":2.7}}
{"id":"graphics.newText","params":{"text":"AI 직원은\n24시간 출근 중","position":[540,400],"size":104,"font":"Apple SD Gothic Neo","fontStyle":"Heavy","seconds":2.5,"track":1,"newClip":true}}
{"id":"graphics.set","params":{"props":{"align":"center","fill_color":"#FFFFFF","stroke":true,"stroke_color":"#0B1B2B","stroke_width":8,"shadow":true,"shadow_opacity":60,"shadow_blur":24}}}
{"id":"clip.audioGain","params":{"clips":[15,18,21],"mode":"set","db":-12}}
{"id":"clip.audioGain","params":{"clips":[23],"mode":"set","db":-10}}
{"id":"essentialSound.setType","params":{"clips":[22],"type":"dialogue"}}
{"id":"essentialSound.setType","params":{"clips":[23],"type":"music"}}
{"id":"essentialSound.generateDucking","params":{"clips":[23]}}
{"id":"captions.import","params":{"path":"/Users/me/Movies/launch/captions.srt"}}
{"id":"captions.setStyle","params":{"track":"C1","font":"Apple SD Gothic Neo","fontStyle":"Bold","size":42,"background":false,"outline":4,"outlineColor":"#000000","margin":0.18}}
{"id":"file.saveAs","params":{"path":"/Users/me/Movies/launch/launch.fcproj"}}
{"id":"file.exportMedia","params":{"path":"/Users/me/Movies/launch/final.mp4","preset":"YouTube Shorts 1080×1920","burnCaptions":true}}
```

- **Numbers.** `file.import` prints the item numbers in the order of the files, and `timeline.place` prints the clip numbers: picture first, then its sound. The same script always gives the same numbers, so write the first lines, run them, read the numbers, and use them in the lines that follow. Titles take numbers too, with gaps between them.
- **Time.** `playhead.set` decides where a title starts and where a keyframe goes. Times are in seconds.
- **Picture size.** `clip.fillFrame` fills the frame and crops what is left over; `clip.fitToFrame` shows the whole picture.
- **Titles.** `position` is the middle of the first line when `align` is `center`. On a 1080-wide frame, 104 fits about nine Korean letters per line. Break lines yourself with `\n`.
- **Fonts.** Heavy Korean type comes from the computer: `Apple SD Gothic Neo` / `Heavy` on a Mac, `Malgun Gothic` / `Bold` on Windows, `Noto Sans CJK KR` / `Black` on Linux. `fonts.list` shows what is there.
- **Sound.** The clips' own sound is lowered, and the music makes room for the voice wherever the voice speaks. The export presets for social media level the loudness to −14 LUFS.
- **Captions.** `burnCaptions` draws them into the picture. For a separate caption file, leave it out and add `"captionSidecar":"srt"`.

## More edits

Add these to the script before `file.saveAs`, with your own numbers.

Still picture with a slow push-in (place it, note its number and the scale that `clip.fillFrame` prints, then go about 15% larger at the end):

```jsonl
{"id":"playhead.set","params":{"seconds":0}}
{"id":"effects.setParam","params":{"clip":14,"effect":"motion","param":"scale","value":150,"keyframe":true}}
{"id":"playhead.set","params":{"seconds":2.4}}
{"id":"effects.setParam","params":{"clip":14,"effect":"motion","param":"scale","value":173,"keyframe":true}}
```

Pan: the same with `"param":"position"`, for example `[540,960]` to `[600,960]`. A shot enlarged to 115% of the frame can move 7.5% of the frame's width to each side before its edge shows.

Title that fades in:

```jsonl
{"id":"playhead.set","params":{"seconds":0.2}}
{"id":"effects.setParam","params":{"clip":26,"effect":"opacity","param":"opacity","value":0,"keyframe":true}}
{"id":"playhead.set","params":{"seconds":0.45}}
{"id":"effects.setParam","params":{"clip":26,"effect":"opacity","param":"opacity","value":100,"keyframe":true}}
```

One look for all shots, and a faster shot (picture and sound together):

```jsonl
{"id":"lumetri.applyPreset","params":{"name":"Teal Shadows, Warm Skin","clips":[14,17,20]}}
{"id":"clip.speedDuration","params":{"clips":[20,21],"speed":120}}
```

`lumetri.presets` lists the looks. Clips from different models or cameras are matched first, with `.cube` files: `light-and-color.md`. A logo is a transparent PNG placed on `V3`, sized with `scale` and moved with `position`.

## Look at one frame

```jsonl
{"id":"playhead.set","params":{"seconds":3}}
{"id":"file.exportFrame","params":{"path":"/Users/me/Movies/launch/frame3.png"}}
```

## Other shapes and formats

| For | Preset |
|---|---|
| Shorts, Reels, TikTok | `YouTube Shorts 1080×1920`, `Instagram Reels 1080×1920`, `TikTok 1080×1920` |
| YouTube and wide screens | `YouTube 1080p Full HD`, `YouTube 2160p 4K Ultra HD` |
| A master for another editor | `Apple ProRes 422 HQ` |

A second shape is a second script with its own `width`, `height`, and title positions.

## When the user has changed the project in the app

Running `edit.jsonl` again writes the project anew. Once the user has edited it, open their project and change that, so their work stays. A project file newer than your last run was edited by the user. The numbers come from `sequence.inspect`.

```jsonl
{"id":"file.open","params":{"path":"/Users/me/Movies/launch/launch.fcproj"}}
{"id":"graphics.setText","params":{"clip":28,"text":"AI 직원은\n쉬지 않습니다"}}
{"id":"file.save"}
{"id":"file.exportMedia","params":{"path":"/Users/me/Movies/launch/final.mp4","preset":"YouTube Shorts 1080×1920","burnCaptions":true}}
```

## Find another command

FilmCraft has about 750. On Windows and Linux, `filmcraft-cli commands <word>` lists the matching ones with their parameters. On a Mac, look them up at https://github.com/storytold/filmcraft.
