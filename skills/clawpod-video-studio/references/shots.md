# Shots and sound

## Make a shot

With a previs, `previs/out/prompts.md` has the prompt and names the clip and pictures to attach; how to hand them over is in `previs.md`, step 5. Without one, `video_generate` takes:

- `prompt`: subject and what it does, place, light (on which side of the frame: `light-and-color.md`), camera, look. One action and one camera move per shot, the camera in numbers from `camera.md` ("35 mm, camera at chest height, slow dolly in from 2.5 to 1.8 m, then hold"). Leave empty space where the title goes ("empty dark wall in the upper third"). Titles, prices and logos are added in the editor, so ask for "no text, no captions".
- `aspectRatio`: the film's shape. `durationSeconds`: the shot plus a second or two, so the cut can land on the best moment. `action: "list"` shows what the model supports.
- `model`: leave it empty, so the agent's configured video model is used; fill it in when the user names a model.
- `audio`: on when the scene's own sound helps.

One clip is made at a time, in the background. When it arrives, copy it into `clips/` under its number and letter and start the next; work on voice, titles, and captions meanwhile. In a room, one short line per finished clip is enough, and the finished film is what you show in full.

Prompt example: "Vertical 9:16. A tired office worker in a dark navy shirt sits alone at night at a desk covered with papers, rubs his eyes, then looks up at the screen. City lights behind the window, one warm desk lamp, cold blue ambience. 40 mm lens at eye level, very slow dolly in from 2 to 1.6 m. Empty dark wall in the upper third. Photorealistic, shallow depth of field, no text, no captions."

**Cheap first.** One try of each clip at the lowest resolution the model offers, next to its previs. Repeat only what failed, changing one thing. Then the chosen ones in the final resolution. Write the credits of every try into the clip table of `project.md`.

One clip can give two shots: the whole picture first, then a later moment enlarged to 135–150%.

## The same person, product, or place in every shot

1. Their reference pictures come from `clawpod-image-studio` (`refs/`), the product from the user's own photo.
2. The fixed words from `project.md` go into every prompt letter for letter: person, clothes, light, look.
3. The model takes reference pictures: attach face and body, or front and back, of everybody in the shot, with `imageRoles` `reference_image`. The model takes only a first frame: have that frame made from the references first and give it as `image` with `imageRoles: ["first_frame"]`; the prompt then describes only the movement.
4. More than three people in one clip mix up easily: split the shot.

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

One file per spoken line, named after its shot (`sound/line-08.mp3`). When people speak on screen, the video model makes the voice with the picture; keep that sound if it is clear, and use these files for voice-over. Soniox speaks whenever you have it; the free service is for an agent without it:

```bash
if openclaw infer tts providers --json | grep -q '"active": "soniox"'; then
  voice() { openclaw infer tts convert --voice Jiwoo --text "$2" --output "$1.mp3"; }
else
  voice() {
    for try in 1 2 3 4 5 6; do
      uvx -q edge-tts --voice ko-KR-SunHiNeural --text "$2" --write-media "$1.mp3" && return
      sleep 15
    done
  }
fi
voice line-01 "밤 열한 시, 아직도 사무실."
voice line-02 "이제 AI 직원이 대신 일합니다."
ffmpeg -hide_banner -i line-01.mp3 -af silencedetect=n=-40dB:d=0.3 -f null - 2>&1 | grep -E "Duration|silence_start"
```

- Soniox: Jiwoo and Mina are women, Seojun, Minjun and Daeho men; `openclaw infer tts voices` lists the others, and every one speaks every language. Without `--voice` it is your own voice.
- Free service: `ko-KR-SunHiNeural` is a woman, `ko-KR-InJoonNeural` a man; `uvx -q edge-tts --list-voices` lists the others, each for its own language. It answers "429" when it is busy; the loop tries again.
- A file can end with almost a second of silence. The last `silence_start` is where the speech ends: use it for caption times and for how long the shot has to be.
- When neither answers, `say -v Yuna -o line-01.aiff "…"` on a Mac speaks Korean.

## Music and effects

Music from `music_generate` when you have it, or a track the user supplies; without either, voice and the sound of the scenes carry the film. Effects from the `소리` column: the clips' own sound first, single effects with `clawpod-higgsfield` when it is connected. How to plan them: `directing.md`, "Sound".

## Captions

Write `captions.srt` for FilmCraft and Premiere Pro; in Final Cut Pro captions are part of the project file. Break a line after about 17 Korean letters on a 1080-wide frame, where the sentence pauses.
