# Shots and sound

## Shot list

Write it before generating. Generate a second or two more than the film uses, so the cut can land on the best moment. One clip can give two shots: the whole picture first, then a later moment enlarged to 135–150%.

| # | Film time | Picture and action | Camera | On screen | Spoken |
|---|---|---|---|---|---|
| 1 | 0–2.5 s | A tired employee alone in a dark office rubs his eyes, papers everywhere | slow push-in | 오늘도 야근? | 밤 열한 시, 아직도 사무실. |
| 2 | 2.5–5.5 s | Rows of glowing glass domes, a small figure working in each | fast dolly through the middle | AI 직원은 24시간 출근 중 | 이제 AI 직원이 대신 일합니다. |

## Make a shot

`video_generate` with:

- `prompt`: subject and what it does, place, light, camera move, look. One action per shot. Leave empty space where the title goes ("empty dark wall in the upper third"). Titles, prices, and logos are added in the editor, so ask for "no text, no captions".
- `aspectRatio`: the film's shape. `durationSeconds`: the shot plus a second or two. `action: "list"` shows what the model supports.
- `model`: leave it empty, so the agent's configured video model is used; fill it in when the user names a model.
- `audio`: on when the scene's own sound helps.

One clip is made at a time, in the background. When it arrives, copy it into the film's folder and start the next; work on voice, titles, and captions meanwhile. In a room, one short line per finished clip is enough, and the finished film is what you show in full.

Prompt example: "Vertical 9:16. A tired office worker in a dark navy shirt sits alone at night at a desk covered with papers, rubs his eyes, then looks up at the screen. City lights behind the window, one warm desk lamp, cold blue ambience. Slow push-in at eye level. Empty dark wall in the upper third. Photorealistic, shallow depth of field, no text, no captions."

## The same person, product, or place in every shot

1. Make one reference picture with `image_generate` (see `clawpod-image-studio`), or use the user's own product photo.
2. Make the first frame of each shot from that picture: "Same man, same navy shirt, same face, now standing by the window in morning light".
3. Give that frame to `video_generate` as `image` with `imageRoles: ["first_frame"]`, and let the prompt describe only the movement.
4. Repeat the same words for person, clothes, light, and look in every prompt.

To change a clip, use `task: "edit"` with `sourceVideoId` set to its videoId; to make it longer, `task: "extend"`. If the model has neither, make the shot again.

## Look before you edit

Read the size, length, and frame rate with `ffprobe`, since the model may return another size than you asked for, and open a few frames:

```bash
ffmpeg -v error -y -i cut1.mp4 -vf "fps=1,scale=320:-2,tile=8x1" -frames:v 1 cut1.jpg
```

Check faces and hands, stray letters, bars at the edges, jumps, and that the product looks like the real one. Note the best second to start from: it is `sourceIn` in FilmCraft and `start` in Final Cut Pro. A bar at an edge disappears when the shot is enlarged a little in the editor.

Listen for speech and music in the clip too (`ffmpeg -i cut1.mp4 -af volumedetect -f null -`, or `openclaw infer audio transcribe --file cut1.mp4`). Turn a clip that speaks all the way down, -96 dB, under your own voice-over.

## No video model, or a calm film

Still pictures with camera moves work well for explainers and product films: make them at 2K and move them as in `pacing-and-motion.md`.

## Voice

One file per spoken line. Name a voice of the film's language, since the default voice may read only English:

```bash
voice() {
  for try in 1 2 3 4 5 6; do
    openclaw infer tts convert --model microsoft/ko-KR-SunHiNeural --voice ko-KR-SunHiNeural --text "$2" --output "$1.mp3" && return
    sleep 15
  done
}
voice line1 "밤 열한 시, 아직도 사무실."
voice line2 "이제 AI 직원이 대신 일합니다."
ffmpeg -hide_banner -i line1.mp3 -af silencedetect=n=-40dB:d=0.3 -f null - 2>&1 | grep -E "Duration|silence_start"
```

- `ko-KR-SunHiNeural` is a woman, `ko-KR-InJoonNeural` a man; `openclaw infer tts voices` lists the others.
- The free service answers "429" when it is busy; the loop tries again.
- Each file ends with almost a second of silence. The last `silence_start` is where the speech ends: use it for caption times and for how long the shot has to be.
- On a Mac, `say -v Yuna -o line1.aiff "…"` speaks Korean without a service.

## Captions

Write `captions.srt` for FilmCraft and Premiere Pro; in Final Cut Pro captions are part of the project file. Break a line after about 17 Korean letters on a 1080-wide frame, where the sentence pauses.
