# Prompting, sizes, and worked briefs (OpenAI gpt-image-1)

## Size and quality defaults

The model renders three sizes only. Pick the size closest to the target aspect, then crop (see `finishing.md`). Write the crop into the prompt ("subject centred, keep 15% empty margin top and bottom") so nothing important sits in the area you will cut.

| Target | Aspect | Request `size` | Crop after | Final export |
|---|---|---|---|---|
| Instagram feed, avatar, product tile | 1:1 | `1024x1024` | none | 1080×1080 |
| Instagram portrait, 4:5 ad | 4:5 | `1024x1536` | centre 1024×1280 | 1080×1350 |
| Story, Reels, Shorts cover | 9:16 | `1024x1536` | centre 864×1536 | 1080×1920 |
| Web hero, slide, YouTube thumbnail | 16:9 | `1536x1024` | centre 1536×864 | 1920×1080 |
| Blog header, landscape photo | 3:2 | `1536x1024` | none | 1536×1024 |
| Poster, flyer | 2:3 | `1024x1536` | none | 1024×1536, upscale ≤1.5× |

| `quality` | Use for | USD per image (square / non-square, price table in the harness) |
|---|---|---|
| `low` | Exploring 3–4 directions quickly | 0.011 / 0.016 |
| `medium` (default) | Most deliverables: social, blog, slides | 0.042 / 0.063 |
| `high` | Hero visuals, posters, fine texture, small detail | 0.167 / 0.25 |

Always set `size` and `quality` in `options`; when they are missing the estimate assumes the most expensive case. Other options: `background` (`transparent` needs `output_format` `png` or `webp`), `output_format` (`png`, `jpeg`, `webp`), `output_compression` (0–100, jpeg/webp), `moderation`. Explore with `count` 2–4 at `low`, then render the chosen direction once at `medium` or `high`.

## Prompt template

Write the prompt in English even for a Korean brief; it follows composition and lighting words more reliably. Fill every line that applies, in this order:

```text
Subject and action: <who/what, doing what, exact product details that matter>
Setting: <place, background, props>
Composition: <shot size, camera angle, where the subject sits, where empty space must stay for text>
Lighting: <key light direction and quality, time of day>
Style and medium: <photo with lens/film, or flat vector illustration, 3D render, watercolour…>
Colour: <palette names or hex values, brand colours>
Mood: <2–3 adjectives>
Exclude: no text, no letters, no logos, no watermark, <other things to avoid>
```

- Say what you want, not only what to avoid. Use concrete nouns ("ceramic mug with a matte sage glaze") over adjectives ("beautiful mug").
- Never ask the model to write Korean (or any exact) text, logos, prices or dates. Leave the space empty and add the text afterwards with ImageMagick (`finishing.md`). The model garbles Hangul.
- Real products, people and brand marks are not reproduced faithfully. Generate the scene, then composite the supplied photo or logo, or say plainly the image is a concept.
- Change one thing per revision and name the defect you are fixing ("the mug handle is cut off: move the mug left, show the whole handle").

## Worked briefs

Each brief shows the request, the options, the prompt, and what to do after generation.

1. **카페 신메뉴 인스타 피드 (4:5).** "겨울 한정 딸기 라떼 인스타 피드 이미지. 따뜻하고 아늑하게. 메뉴명은 이미지에 넣어 주세요."
   `{"size":"1024x1536","quality":"medium"}`
   > Tall glass of strawberry latte with visible pink strawberry purée layers and milk foam, on a light oak café table by a window. Small bowl of fresh strawberries and a knitted coaster beside it. Composition: glass in the lower centre, the top 25% of the frame is soft out-of-focus window light with no objects, for a title. Lighting: soft late-afternoon window light from the left, warm reflections. Style: food photograph, 50mm lens, f/2.8, shallow depth of field. Colour: cream, blush pink, warm oak. Mood: cosy, wintry, inviting. Exclude: no text, no letters, no logos, no watermark.
   After: crop centre 1024×1280, resize 1080×1350, add "겨울 한정 딸기 라떼" in Noto Sans CJK KR Bold in the empty top area.

2. **B2B SaaS 웹 히어로 (16:9).** "물류 데이터 플랫폼 랜딩 페이지 히어로. 왼쪽에 헤드라인 들어갈 자리."
   `{"size":"1536x1024","quality":"high"}`
   > A modern logistics control room seen at eye level, one operator in a navy jacket looking at a large wall of glowing route maps. Composition: operator and screens on the right 55% of the frame; the left 40% is a clean, dark, softly lit wall with nothing on it. Lighting: cool screen glow as key light, subtle warm rim light. Style: editorial photograph, 35mm lens, realistic. Colour: deep navy #0B1F3A, teal #13B5B1 accents. Mood: calm, competent, precise. Exclude: no text, no readable numbers, no logos.
   After: crop centre 1536×864, resize 1920×1080, place the headline in the left 40%.

3. **사내 교육 슬라이드 삽화 (16:9).** "정보보안 교육 자료용, 피싱 메일을 구별하는 직원 일러스트."
   `{"size":"1536x1024","quality":"medium"}`
   > Flat vector illustration of an office worker at a laptop holding a magnifying glass up to an email envelope with a fish hook on it. Simple desk with a plant. Composition: subject centred, generous empty space around, plain light background. Style: flat vector, rounded shapes, 2px consistent outlines, no gradients. Colour: white background, navy #1F3A5F, coral #FF6B5B accents, light grey. Mood: friendly, alert. Exclude: no text, no letters on the envelope or screen.

4. **화장품 상세페이지 제품 컷 (1:1).** "새 수분 세럼 출시. 흰 배경 제품 사진 느낌으로."
   `{"size":"1024x1024","quality":"high","background":"opaque"}`
   > A frosted glass dropper bottle of facial serum standing on a white acrylic block, a few clear water droplets and a sprig of green tea leaves beside it. Composition: bottle centred, occupying 60% of the height, straight-on eye-level view. Lighting: large softbox from above-left, gentle shadow to the right, crisp highlights on the glass. Style: e-commerce product photograph, 100mm macro lens, high detail. Colour: white, pale green, clear glass. Exclude: no label text, no brand marks.
   After: this is a concept, not the client's bottle. For the listing, composite the real product photo or use this only as a mood reference.

5. **블로그 썸네일 + 한국어 제목 (16:9).** "'2027 연말정산 달라지는 점' 블로그 썸네일."
   `{"size":"1536x1024","quality":"medium"}`
   > Top-down view of a tidy desk with a calculator, a pen, a coffee cup and neatly stacked receipts, arranged along the right and bottom edges. Composition: the left 60% of the frame is an empty light-blue desk surface. Lighting: bright even daylight. Style: clean flat-lay photograph. Colour: pastel blue #DCEBFA surface, white, warm wood. Mood: clear, organised. Exclude: no text, no numbers, no letters anywhere.
   After: crop to 1920×1080 and overlay the Korean title with a caption box on the left (`finishing.md`).

6. **연말 행사 포스터 (2:3, 인쇄).** "사내 송년회 포스터 배경. 밤, 조명, 축제 분위기. 행사 정보는 아래에 넣을 예정."
   `{"size":"1024x1536","quality":"high"}`
   > Rooftop terrace at night strung with warm bulb lights, blurred city skyline behind, a long table with candles and glasses. Composition: scene in the upper 60%; the bottom 35% fades into an even dark navy area with no objects. Lighting: warm bokeh, golden practical lights. Style: cinematic photograph, 35mm, shallow depth of field. Colour: navy, gold, warm amber. Mood: festive, warm, elegant. Exclude: no text, no people's faces in focus.
   After: add event details in the bottom area; upscale at most 1.5× for print and say so if the print size needs more.

7. **LinkedIn post image for a fintech report (1:1).** "Abstract visual for our Q4 payments report post. Brand blue, nothing cheesy."
   `{"size":"1024x1024","quality":"medium"}`
   > Abstract composition of translucent glass ribbons flowing in a gentle upward curve, suggesting growth and movement of money, over a smooth gradient. Composition: ribbons enter from the lower left and rise to the upper right; the upper left quarter stays clear. Lighting: soft studio light with subtle caustics. Style: minimal 3D render, smooth materials, high detail. Colour: brand blue #1A56DB to light #E8F0FE gradient, white highlights. Mood: confident, modern, calm. Exclude: no text, no currency symbols, no charts with numbers, no logos.

8. **App onboarding illustration, transparent background.** "Spot illustration of a plant growing from a phone for our savings app onboarding screen."
   `{"size":"1024x1024","quality":"medium","background":"transparent","output_format":"png"}`
   > Isometric illustration of a smartphone lying flat with a small green sprout with three leaves growing out of its screen, two gold coins beside it. Composition: centred, the object fills 70% of the frame, isolated on a transparent background, no ground shadow. Style: clean isometric vector, soft gradients, rounded edges. Colour: mint #3CCB8F, deep green #0E6B4E, gold #F5B83D, white phone. Mood: hopeful, simple. Exclude: no text, no background, no shadow plane.
   After: check the alpha edge on a dark and a light background.

9. **인테리어 무드보드 (3:2).** "30평대 아파트 거실 리모델링 제안서용 무드 이미지. 북유럽 스타일, 밝은 우드."
   `{"size":"1536x1024","quality":"high"}`
   > Bright Scandinavian living room in a Korean apartment with a large window and balcony door, light oak floor, low linen sofa in oatmeal, round white oak coffee table, wool rug, a tall monstera in the corner. Composition: wide shot from the room corner at chest height, straight verticals. Lighting: soft morning daylight from the window, no harsh shadows. Style: interior architecture photograph, 24mm tilt-shift, realistic. Colour: white walls, light oak, oatmeal, sage green. Mood: airy, calm, lived-in. Exclude: no text, no logos, no people.
   After: label the image "컨셉 이미지" in the proposal; it is not a rendering of the client's floor plan.

10. **피트니스 앱 스토리 광고 (9:16).** "20대 대상 홈트 앱 스토리 광고. 역동적으로. 상단에 카피, 하단에 버튼 자리."
    `{"size":"1024x1536","quality":"medium"}`
    > Young woman in a bright coral sports top mid-jump during a home workout in a sunlit studio apartment, yoga mat on a wooden floor, motion in her ponytail. Composition: subject in the vertical centre band, full body visible; the top 20% and bottom 20% are plain light wall and floor with no objects; keep her within the centre 85% of the width. Lighting: bright daylight with crisp shadows. Style: energetic lifestyle photograph, 28mm lens, slight motion blur on the hands only. Colour: coral #FF5A5F, white, light wood. Mood: energetic, fun, determined. Exclude: no text, no logos, no gym equipment brands.
    After: crop centre 864×1536, resize 1080×1920, put the copy in the top band and the button in the bottom band.

## Common failures and fixes

| What you see | Fix |
|---|---|
| Broken or invented Hangul, fake letters | Prompt "no text, no letters" and add the text with ImageMagick |
| Subject cut off after cropping | Say where the subject sits and which bands stay empty; regenerate |
| Wrong product shape, label, or logo | Composite the real asset; never present the generated one as the product |
| Extra or fused fingers, odd eyes | Regenerate with "hands relaxed at sides" or a wider shot; avoid close-up hands |
| Flat or muddy colour | Name light direction and palette hex values; or finish with `-modulate`/`-level` |
| Looks like stock clip art | Name a medium, lens, and one specific detail; drop generic words like "beautiful" |
| Transparent background has a halo | Use `background: transparent` with `png`; check on dark and light backdrops |
