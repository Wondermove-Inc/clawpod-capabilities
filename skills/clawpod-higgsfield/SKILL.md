---
name: "clawpod-higgsfield"
description: "Use when the user wants Higgsfield, Kling, a UGC clip, dubbing, voice change, sound effects, color look, trained face, virality score. Ads, short dramas, films: clawpod-video-studio. Plain picture or clip: image_generate, video_generate."
---

# ClawPod Higgsfield

Higgsfield makes images, video, voices, and websites on the user's own account and credits. It comes with more than 200 ready recipes: ads, dramas, anime, explainers, color looks, sound design. Call it from the shell with `mcporter`, which is on every agent.

## When to use it

| The user wants | Use |
|---|---|
| A whole film of several shots: "광고 만들어줘", "숏드라마 만들어줘", a promo, a brand film | start in `clawpod-video-studio`: it plans and edits, you shoot its clips, see "Shots of a film". Not installed: the recipe below that fits |
| One recipe job: a creator's review, an unboxing, a try-on, a set of ad versions, one presenter, a faceless explainer | this skill |
| A finished video changed: dubbed, another voice, sound effects, new lighting or color look, virality score | this skill |
| The same real person or character in many pictures and shots | this skill |
| Higgsfield or Kling by name, or a model your own tools do not have | this skill |
| One picture or one clip, no model named | `image_generate` or `video_generate`: the models chosen for this agent in the portal |
| Cutting, titles, captions in the user's own editor | `clawpod-video-studio`; clips from Higgsfield go in like any other clip |

## Right after installation

When the user has just installed this, say that ClawPod Higgsfield is installed but not connected yet, and start the sign-in below in the same message. At any other time start it only for a request that needs Higgsfield; a film goes on with your own tools meanwhile. Tell the user:

- what they can ask for now: review clips, faceless explainers, dubbing, sound effects, new lighting and color, Kling clips
- that they need a Higgsfield account; https://higgsfield.ai makes one for free, and Kling, trained faces, and virality scores need a paid plan
- the sign-in link and its steps

When it is connected, say so with the plan and the credits left, and suggest a first job that this plan can do. If the user leaves it for later, start the sign-in again at their first Higgsfield job.

## Connect

This line shows the credits and the plan when the account is connected:

```bash
mcporter call higgsfield.balance --no-oauth
```

"Unknown MCP server" or "Authorization required" means the user has to sign in:

1. Start the sign-in. It waits for an hour in the background and prints the address:

   ```bash
   mcporter config add higgsfield https://mcp.higgsfield.ai/mcp --auth oauth --scope home
   nohup setsid mcporter --oauth-timeout 3600000 auth higgsfield --no-browser > /tmp/higgsfield-login.txt 2>&1 &
   sleep 8; grep -m1 '^https' /tmp/higgsfield-login.txt
   ```

2. Send the user the sign-in link with these steps. They open it in their own browser; Higgsfield's pages are too heavy for the browser on your desktop.

   > **Sign in to Higgsfield:** (the full address from step 1, as a link)
   >
   > 1. Open the link on your computer, sign in, and approve.
   > 2. At the end the browser shows a page that does not open. That is right.
   > 3. Copy the whole address of that page, which starts with `http://127.0.0.1:`, and paste it here soon. Or open my desktop in the portal and paste it into the address bar of the browser there.
   >
   > If a page with plans appears, choose **Skip** at the top right (건너뛰고 MCP로 이동). Nothing is bought.
   >
   > The connected account pays for every Higgsfield job I do, whoever asks.

   That address is the only thing that brings the approval from their browser to you. It works once, for a short time, and only with the sign-in waiting on your side.
3. When the address arrives, pass it on in single quotes and check the connection. When the user pasted it on your desktop, only check. The answer says "Authorization successful" or what was missing:

   ```bash
   curl -s 'http://127.0.0.1:PORT/callback?code=…&state=…'; sleep 5; mcporter call higgsfield.balance --no-oauth
   ```

The connection stays after a restart. To change the account, add `--reset` to the `auth` line. With several workspaces, `list_workspaces` shows them and `select_workspace` chooses whose credits are used.

## Call a tool

```bash
mcporter call higgsfield.models_explore --no-oauth --args '{"action":"search","type":"video","query":"kling 3.0"}' --output text
```

There are about 280 tools. Find one by a word, then read its description and arguments:

```bash
mcporter list higgsfield --no-oauth --json > /tmp/higgsfield-tools.json
jq -r '.tools[] | "\(.name): \(.description[:120])"' /tmp/higgsfield-tools.json | grep -i voice
jq '.tools[] | select(.name=="voice_change") | {description, inputSchema}' /tmp/higgsfield-tools.json
```

## Find the recipe

For an ad, a story, an explainer, a thumbnail, a product shoot, dubbing, sound, or a look, there is a recipe that says how to do it well. List them, save the one that fits to a file, read it to the end, and follow it:

```bash
mcporter call higgsfield.get_preset_instructions --no-oauth --output text > /tmp/higgsfield-recipes.txt
grep '^- /' /tmp/higgsfield-recipes.txt | grep -i drama | cut -c1-300
mcporter call higgsfield.get_preset_instructions --no-oauth --args '{"preset":"/short-drama"}' --output text > /tmp/higgsfield-recipe.md
```

| Job | Recipe or tool |
|---|---|
| Product review, unboxing, try-on, how-to by a creator | `/ugc-video` |
| Ads from a product page or brand, static ad sets | `/ads-studio`, `/marketing` |
| A new version of an existing ad | `/marketing-adapt-video`, `/ad-multiplier`, `/marketing-localize-ads` |
| Short with one presenter, drama, anime | `/shorts`, `/short-drama`, `/anime-studio` |
| Narrated video without a presenter | `/faceless-video` |
| Product photos, thumbnail, brand material | `/product-photoshoot`, `/thumbnail-generation`, `/brand-asset-creation` |
| Dubbing, sound effects | `/dubbing`, `/sfx` |
| Lighting and color looks for a finished video | names ending in `-hf` |
| Trained face, from 5 to 20 photos of one person | tool `show_characters` with `action` `train`, then `generate_image` with `model` `soul_2` and the `soul_id` |
| Another voice in a video | tools `list_voices` and `voice_change` |
| Virality score of a finished video | tool `virality_predictor` |

- A recipe's own pages, such as `references/formats/review.md` in `/ugc-video`, load the same way: `{"preset":"/ugc-video/references/formats/review"}`.
- Recipes are written for chat apps that open Higgsfield's windows. In place of a window (upload widget, gallery, wizard), do that step yourself: upload as below, show choices as pictures or a short list in the chat, and follow the `fallback` steps a tool returns.
- `sandbox_exec` in a recipe is a computer at Higgsfield with ffmpeg and fonts; use it as the recipe says.
- Say the language of speech and on-screen text in every prompt, since recipes start from English.

When the user wants only a plan, write the story, shots, and price from the recipe and the price lookups, and choose what it would ask for.

A single clip or picture with a model the user named needs no recipe: look the model up with `models_explore` and make it.

## Make it

1. **Look up the price** with `estimate_video_cost` or `estimate_image_cost`, which take the same `params` as `generate_video` and `generate_image`, or `estimate_audio_cost`. This is free. Tell the user the credits and go on when the request already asks for the result; for a tool without an estimate, say that too.
2. **Upload files** from your workspace. `media_upload` returns a ready `curl` command; run it in the folder of the file, then confirm with `type` `image`, `video`, or `audio`:

   ```bash
   mcporter call higgsfield.media_upload --no-oauth --args '{"filename":"first.png"}' --output text
   mcporter call higgsfield.media_confirm --no-oauth --args '{"type":"image","media_id":"<media_id>"}' --output text
   ```

3. **Generate**, then ask for the status until it says `completed` or names a failure, and save the file. Pictures take seconds, video one to several minutes; make the other parts meanwhile, and keep asking until it is done.

   ```bash
   mcporter call higgsfield.generate_video --no-oauth --args '{"params":{"model":"kling3_0","prompt":"Slow push-in on the glass, milk swirls into the strawberry","aspect_ratio":"9:16","duration":5,"sound":"off","medias":[{"role":"start_image","value":"<media_id>"}]}}' --output text
   mcporter call higgsfield.job_status --no-oauth --args '{"jobId":"<job id>","sync":true}' --output text
   curl -fsSL "<result address>" -o clip.mp4
   ```

   Each tool names its inputs its own way, so read its arguments first. For a prompt with an apostrophe, write the JSON to a file and pass `--args "$(cat args.json)"`. An accepted job is paid for: when something breaks off, ask `job_status` again; `show_generations` with `only_completed` false lists the jobs.
4. **Look at the result and deliver the file**, in a room as a chat card with the `a2ui-chat-cards` skill, with the credits used (`transactions`) and left (`balance`).

## Shots of a film

You are the camera and sound unit: clips that follow the storyboard and the previs, the same faces in all of them, dubbing, effects, light and colour. How to hand over a previs clip, which model, prices and what to repeat: `references/film-shots.md`.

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

## When Higgsfield says no

- The plan does not include a model or tool ("basic plan required"): the price lookup does not show this, and no credits are taken. Kling is one of these on the free plan. Tell the user, give the plan page (https://higgsfield.ai/pricing), and offer what their plan or this agent's own model can do. On the free plan, `z_image` for pictures and `minimax_hailuo` for a 6-second clip from a picture worked.
- "Authorization required": connect again, as above.
- The content is refused (`nsfw`, `ip_detected`): say so and offer another wording.
- Not enough credits: say how many are missing.

Buying plans and credits is done by the user on higgsfield.ai.
