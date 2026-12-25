---
name: "clawpod-image-studio"
description: "Use when the user wants an image made or edited: photos, illustrations, ads, thumbnails, posters, retouching, background removal, compositing, titles, layered PSD, or reference pictures for a film. For video use clawpod-video-studio."
---

# ClawPod Image Studio

Make the picture with `image_generate`, finish it in PhotoCraft (`photocraft-cli`, a layered photo editor on the agent image).

## Which tool does what

| Job | Tool |
|---|---|
| New picture, new scene, different style or pose | `image_generate` |
| Exact shape, count or angle of a thing that has no photo yet, the same thing in many colours or views | `3d-render` |
| Add, remove, or replace something large; extend a scene | `image_generate` with the picture as `image`, then keep only the changed area in PhotoCraft |
| Exact text, prices, dates, logos | PhotoCraft |
| New background or scene for the user's real product or person | Cut out of their own photo in PhotoCraft, scene from `image_generate`, composite in PhotoCraft |
| Light, colour cast, contrast of a photo; several pictures in one look | `scripts/develop.py` |
| Sharpness, crop, small blemishes, shadows | PhotoCraft, ImageMagick |
| Several sizes, print file, transparent PNG, editable PSD | PhotoCraft |

## Steps

1. **Settle the brief.** What it is for, final size, text that must appear, what must stay real (product, face, logo), look. Choose sensible values for what is missing and say what you chose. Ask only for what you cannot choose, such as which product photo to use.
2. **Generate.** Read `references/aim.md`: campaign or clean, and what every prompt says. Change the finished prompt on the card for this kind of picture (`references/food-and-products.md`, `references/people-and-places.md`) to the brief. Sizes and shapes: `references/prompting.md`. Leave `model` empty: the agent's configured image model is used; fill it in when the user names one. Set `aspectRatio` to the final shape, and `resolution` to `2K` for anything printed, cropped, or shown large. The user described the look: one picture. They left it open and it matters (ad, cover, hero): two or three with different ideas or frames, then choose (`references/choose-and-match.md`).
3. **Open the picture and look at it at full size**: the idea visible or the calm part really calm, one light side, subject, hands and faces, edges, stray letters, room for the text, and what the card says to look for. Fix one named problem per attempt, either with a clearer prompt or by editing the best variant.
4. **Edit in PhotoCraft** with `references/photocraft.md`. Work in one folder in your workspace: copy the generated file there from the path in its result line, so later edits and `image_generate` references can read it. Save a `.psd` master with named layers, then export. After an AI edit of a supplied picture, mask it so only the requested area changes.
5. **Look again at the exported file**: text spelled exactly as given and easy to read at the size people will see it, cut-out edges clean, shadow under the object, light from one direction, nothing important cropped. Fix what you see.
6. **Deliver** the finished files at the sizes asked for, plus the `.psd` when the picture has text or layers someone may change later. In a room, show the final JPG or PNG in a chat card with the `a2ui-chat-cards` skill and attach the `.psd` or print file with `room_send` `files`. Drafts, green plates, and unused variants stay in your folder. Say in a line or two what was generated, what is the user's own photo, and what you chose.

The user's own photos ("보정해 주세요", "사진이 어두워요") start at `references/real-photos.md` and need no step 2.

## For a film

When the pictures belong to a film (reference sheets of people, product and places, first and last frames of shots, title graphics, a thumbnail from the finished film), work in its project folder and follow `references/film-art.md`.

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

Somebody asks here for a whole ad or drama: that is `clawpod-video-studio`; start the folder and go on there.

## References

| Open | When |
|---|---|
| `references/aim.md` | before every new picture: campaign or clean, the idea, what a prompt says |
| `references/light.md` | words for a light, lens, camera height; a result looks flat, pasted or plastic |
| `references/food-and-products.md` | food, drinks, products of any material, cosmetics, shop pages |
| `references/people-and-places.md` | portraits and profiles, people at work, rooms, buildings, fashion |
| `references/prompting.md` | shapes and sizes by use; editing a picture; illustrations, icons, worked briefs; common failures |
| `references/real-photos.md` | the user's own photo: dark, yellow, backlit, flat, tilted, noisy; finish for food, product, portrait, room |
| `references/choose-and-match.md` | picking between variants; menus, product rows and other pictures that should look like one shoot |
| `references/photocraft.md` | cut-outs, compositing, titles, retouching, mockups, batches, other sizes, print |
| `references/film-art.md` | reference sheets, first and last frames from the previs, titles, thumbnail and poster |
| `references/imagemagick.md` | crop, title, logo and export on the lite agent image, which has no PhotoCraft (`command -v photocraft-cli` prints nothing) |

## When something is missing

- `image_generate` is not among your tools: no image model is set for this agent. Tell the user it is chosen in the portal, in the agent's image generation setting. Supplied pictures can still be finished (`references/real-photos.md`) and edited in PhotoCraft.
- The provider refuses a prompt: pass on its reason and offer a version it accepts.
