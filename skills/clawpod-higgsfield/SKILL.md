---
name: "clawpod-higgsfield"
description: "Use when the user wants a finished video or ad made with a professional recipe: UGC and product review ads, short dramas, anime, presenter shorts, faceless explainers, dubbing, voice change, sound effects, relighting and color looks, one trained face across pictures, Kling clips, or a virality score. Runs on their Higgsfield account and credits. For one plain picture or clip use image_generate or video_generate."
---

# ClawPod Higgsfield

Higgsfield makes images, video, voices, and websites on the user's own account and credits. It comes with more than 200 ready recipes: ads, dramas, anime, explainers, color looks, sound design. Call it from the shell with `mcporter`, which is on every agent.

## When to use it

| The user wants | Use |
|---|---|
| An ad with a person using or reviewing the product, an unboxing, a try-on, a set of ad versions | this skill |
| A story: short drama, anime, picture story, narrated explainer, short with one presenter | this skill |
| A finished video changed: dubbed, another voice, sound effects, new lighting or color look, virality score | this skill |
| The same real person or character in many pictures and shots | this skill |
| Higgsfield or Kling by name, or a model your own tools do not have | this skill |
| One picture or one clip, no model named | `image_generate` or `video_generate`: the models chosen for this agent in the portal |
| Cutting, titles, captions in the user's own editor | `clawpod-video-studio`; clips from Higgsfield go in like any other clip |

## Right after installation

Say that ClawPod Higgsfield is installed but not connected yet, and start the sign-in below in the same message. Tell the user:

- what they can ask for now: review ads, short dramas, explainers, dubbing, new lighting and color, Kling clips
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

## When Higgsfield says no

- The plan does not include a model or tool ("basic plan required"): the price lookup does not show this, and no credits are taken. Kling is one of these on the free plan. Tell the user, give the plan page (https://higgsfield.ai/pricing), and offer what their plan or this agent's own model can do. On the free plan, `z_image` for pictures and `minimax_hailuo` for a 6-second clip from a picture worked.
- "Authorization required": connect again, as above.
- The content is refused (`nsfw`, `ip_detected`): say so and offer another wording.
- Not enough credits: say how many are missing.

Buying plans and credits is done by the user on higgsfield.ai.
