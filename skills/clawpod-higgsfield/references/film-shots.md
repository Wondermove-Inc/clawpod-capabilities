# Film shots on Higgsfield

The film's `project.md` says which clip is next, `previs/out/prompts.md` has its prompt and names the files to attach, `refs/` the pictures. Work clip by clip.

## 1. Choose the model

What a model takes changes often, so ask before the first clip of a film:

```bash
mcporter call higgsfield.models_explore --no-oauth --args '{"action":"search","type":"video","query":"video reference"}' --output text
mcporter call higgsfield.models_explore --no-oauth --args '{"action":"search","type":"video","query":"seedance"}' --output text
```

Look for: does it take a **video as reference** together with pictures, how many of each, shortest and longest clip, shapes, lowest resolution, sound. In December 2026 Higgsfield's own pages gave Seedance 2.5 up to 30 seconds in one take and up to 50 references (30 pictures, 10 videos, 10 sounds), and its public command-line guide lists `video_references` and `image_references` for Seedance 2.5 and Gemini Omni Flash, only a start and an end picture for Kling 3.0. The names inside `medias` on your side may differ; `jq '.tools[] | select(.name=="generate_video") | .inputSchema'` on the saved tool list shows them.

| The clip | Model |
|---|---|
| Several people, a camera move, cuts inside the clip | one that takes a reference video |
| One person or product, one move, a perfect start picture | an image-to-video model such as Kling, from `frames/08-first.png` |
| The real person speaks a line | a recipe with voice, or the clip first and `/dubbing` after it |

Stay with one model for all shots of a scene: skin, colour and grain differ from model to model.

## 2. One cheap try

1. Price first: `estimate_video_cost` with the same `params`, for the lowest resolution and for the final one. Tell the user the sum for the whole film once, then go on when they already asked for the film.
2. Upload the previs clip and the pictures (`media_upload`, `media_confirm` with `type` `video` or `image`). Keep the media ids in the clip table: every try and every later change uses them again.
3. Take the prompt from `prompts.md`, or from `prompts-short.md` when it is longer than the model takes (its number of characters stands in the heading). More pictures than the model takes: leave out from the end and delete those numbers from the text. Write `@video1` and `@image1` the way the model names its references, in the same order as you attach them.
4. `generate_video` at the lowest resolution, length equal to the clip (a clip shorter than the model's shortest: make the shortest and cut it in the edit), shape equal to the film. Save as `clips/08-a.mp4`.

```json
{"params": {"model": "<from models_explore>", "prompt": "<from prompts.md>", "aspect_ratio": "16:9", "duration": 4, "resolution": "<lowest>",
  "medias": [{"role": "<its video reference role>", "value": "<id of previs/out/clips/08.mp4>"}, {"role": "<its image reference role>", "value": "<id of refs/minjae-face.png>"}]}}
```

## 3. Choose

Put the try next to the previs with `scripts/compare_takes.sh` of `clawpod-video-studio`, or without that skill look at both side by side: right people in the right places, direction and end framing of the camera, cuts on time, faces and hands. Change one thing per try and keep every try:

| Fault | Change |
|---|---|
| extra or missing people | larger in the picture, "Exactly two people", shorter clip |
| camera drifts | one move only, "one continuous take, no other camera movement" |
| stiff acting | write the action, the reaction and the breath, not the place |
| shapes or flat colours show | better face and body pictures, say first what each shape is |
| product differs | larger, shorter clip, front and back picture |

 After three tries that fail in the same way, change the shot, not the prompt: fewer people, one move less, a shorter clip.

The chosen try goes to full resolution with the same references and, when the model takes one, the same seed. A new run is never exactly the same picture, so compare again.

## The same face through the film

Attach face and body pictures in every clip. For a real person who appears in many films, train the face once (`show_characters`, `action` `train`, 5 to 20 photos) and make the reference pictures with it.

## Sound, voice, look

| Wanted | How |
|---|---|
| Effects of a shot | recipe `/sfx` with the chosen clip; save as `sound/sfx-08.mp3` |
| Another language with moving lips | recipe `/dubbing` on the finished film or on single clips |
| One voice for a character in all shots | `voice_change` with the same voice id, noted next to the person in `project.md` |
| The same light and colour over all clips | one look recipe ending in `-hf` over every clip of the scene, or a colour look in the editor, which costs nothing |
| Will it hold attention | `virality_predictor` on the finished film |

## Write it down

After each clip: model, media ids, tries with credits, the chosen letter and from which second it is good. `transactions` lists what was spent. The film goes on in `clawpod-video-studio` with the comparison and the edit.
