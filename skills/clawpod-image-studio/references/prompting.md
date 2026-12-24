# Prompting `image_generate`

## Shape and size by use

`resolution` `1K` is enough for a feed or a slide; `2K` is the largest the tool makes. The tool uses the closest shape and size the model supports, so read the real size with `identify`.

| Use | `aspectRatio` | Export |
|---|---|---|
| Instagram feed, product tile, avatar | `1:1` | 1080×1080 |
| Instagram portrait, feed ad | `4:5` | 1080×1350 |
| Story, Reels, Shorts cover | `9:16` | 1080×1920 |
| YouTube or blog thumbnail | `16:9` | 1280×720 |
| Web hero, slide | `16:9` | 1920×1080 |
| Blog header, landscape photo | `3:2` | 1536×1024 |
| Poster, flyer | `2:3` (A-series paper: `3:4`, then crop) | see "Print" in `photocraft.md` |

## Prompt template

English prompts follow composition and light words most reliably; Korean works too. Fill the lines that apply:

```text
Idea (campaign): <a place or action from the brief that could really happen, see aim.md>
Subject and action: <who or what at its best second, the details that matter>
Setting: <place, background, props>
Composition: <shot size, camera angle, where the subject sits, which part stays empty for text>
Lighting: <one main light: what, which side, how high; where its shadow falls; how dark the other side is>
Style and medium: <photo with lens, distance and camera height; flat vector illustration, 3D render, watercolor…>
Color: <about 3 names or hex values, brand colors>   ← keep these two in every prompt
Mood: <2 or 3 adjectives>
Leave out: <text, logos, watermark, anything else>
```

- A photograph: campaign or clean first, then the idea or the calm part, `aim.md`. Finished prompts for both: `food-and-products.md`, `people-and-places.md`.
- Exact text goes on in PhotoCraft. A picture where lettering is part of the drawing (a hand-lettered poster, a shop sign, an infographic) can come from the model: put the words in quotes, then read every letter.
- Name the defect in a new attempt: "the handle is cut off: move the mug left and show the whole handle".

## Editing a picture

Pass the picture as `image` (several as `images`) and write three things: what changes, what stays, how it should blend in.

- **Change one thing:** "Remove the cable on the desk. Keep everything else exactly the same: framing, light, colors, all objects. Fill the spot with the same wood grain." Then keep only that area (`photocraft.md`, "Keep everything except one changed area").
- **References:** say what each picture is for: "Use picture 1 for the person's face and hair, picture 2 for the jacket, picture 3 for the lighting."
- **Set of matching pictures:** pass the chosen first picture as a reference for each of the others and repeat the style lines word for word.
- **Extend a scene:** ask for the new `aspectRatio` and say what continues past the edge.

A model redraws a real product, face, or logo a little differently each time. Where it must be exact, composite the user's own photo.

## Worked briefs

1. **카페 신메뉴 인스타 피드** (campaign). "겨울 한정 딸기 라떼 인스타 피드 이미지. 따뜻하고 아늑하게. 메뉴명 넣어 주세요."
   `aspectRatio: "4:5", resolution: "2K"`
   > Idea: the first warm sip by a café window while it snows outside. Tall glass of strawberry latte with visible pink strawberry purée layers and milk foam, on a light oak café table by a window. A small bowl of fresh strawberries and a knitted coaster beside it. Composition: glass in the lower center; the top 25% is soft out-of-focus window light with no objects. Lighting: soft late-afternoon window light from the left, warm reflections. Style: food photograph, 85mm lens, the whole glass sharp, the window soft. Color: cream, blush pink, warm oak. Mood: cozy, wintry, inviting. Leave out: text, logos, watermark.

   Finish: "겨울 한정 딸기 라떼" in the empty top, export 1080×1350.

2. **실제 제품 광고** (campaign). "이 텀블러 사진으로 가을 캠핑 느낌 광고 만들어줘. 가격 29,000원."
   Generate the scene without the product: `aspectRatio: "4:5", resolution: "2K"`
   > Idea: the table is laid for the first cup beside the camp fire. An empty weathered wooden camp table in a pine forest clearing at golden hour, a folded wool blanket and an enamel plate at the far left, soft campfire glow behind. Composition: eye level with the table top; the center of the table is clear, with room for a 25 cm tall bottle; the top 30% is out-of-focus forest. Lighting: warm low sun from the right, long soft shadows to the left. Style: outdoor lifestyle photograph, 50mm lens, table sharp, forest soft. Color: rust orange, pine green, wool grey. Mood: calm, warm, adventurous. Leave out: bottles, cups, people, text, logos.

   Finish: cut out the supplied tumbler, place it on the table with a contact shadow falling to the left, warm it slightly to match the sun, add the title and price. The product stays the user's own photo.

3. **인물 배경 교체.** "이 사진 배경을 사무실로 바꿔줘. 얼굴은 그대로."
   Edit the photo to a flat green background and use it to cut the person out of the original photo (`photocraft.md`, "Cut out a person"), so the face stays theirs. Generate an empty modern office, softly blurred, with light from the same side as in the photo.
   Finish: place the person over the office, match warmth and contrast.

4. **물건 지우기.** "뒤에 있는 쓰레기통만 지워줘."
   Edit with the photo as `image`: "Remove the trash can behind the bench. Keep everything else exactly the same. Continue the hedge and pavement behind it." Finish: keep only that area of the edit over the original.

5. **블로그 썸네일** (clean). "'2027 연말정산 달라지는 점' 블로그 썸네일."
   `aspectRatio: "16:9", resolution: "1K"`
   > Top-down view of a tidy desk with a calculator, a pen, a coffee cup and neatly stacked receipts along the right and bottom edges. Composition: the left 60% is an empty light-blue desk surface. Lighting: bright even daylight. Style: clean flat-lay photograph. Color: pastel blue #DCEBFA surface, white, warm wood. Mood: clear, organized. Leave out: text, numbers, letters.

   Finish: two-line title on the left, heavy weight, readable at phone size.

6. **B2B 웹 히어로** (clean, in the brand's dark colours). "물류 데이터 플랫폼 랜딩 페이지 히어로. 왼쪽에 헤드라인 자리."
   `aspectRatio: "16:9", resolution: "2K"`
   > A modern logistics control room at eye level, one operator in a navy jacket looking at a wall of glowing route maps. Composition: operator and screens on the right 55%; the left 40% is a plain, dark, softly lit wall. Lighting: cool screen glow as the main light, subtle warm rim light. Style: editorial photograph, 35mm lens. Color: deep navy #0B1F3A, teal #13B5B1 accents. Mood: calm, competent. Leave out: readable text and numbers, logos.

7. **행사 포스터 (A3 인쇄)** (campaign). "사내 송년회 포스터. 밤, 조명, 축제 분위기. 행사 정보는 아래에."
   `aspectRatio: "3:4", resolution: "2K"`
   > Idea: the table is ready a minute before the guests come up. Rooftop terrace at night strung with warm bulb lights, blurred city skyline behind, a long table with candles and glasses. Composition: scene in the upper 60%; the bottom 35% fades into an even dark navy area. Lighting: warm glow from the bulbs and candles, the city behind as soft round lights. Style: event photograph, 35mm lens, table sharp. Color: navy, gold, warm amber. Mood: festive, elegant. Leave out: text, people.

   Finish: enlarge to A3 with bleed, then the event details in the bottom area, then the CMYK file for the printer.

8. **투명 배경 아이콘.** "저축 앱 온보딩에 쓸, 휴대폰에서 새싹이 자라는 그림. 배경 투명."
   `aspectRatio: "1:1", resolution: "1K"`
   > Isometric illustration of a smartphone lying flat with a small green sprout growing out of its screen, two gold coins beside it. Composition: centered, the object fills 70% of the frame. Background: one flat solid magenta #FF00FF, no shadow, no gradient. Style: clean isometric vector, soft gradients, rounded edges. Color: mint #3CCB8F, deep green #0E6B4E, gold #F5B83D, white phone. Leave out: text.

   Finish: remove the magenta, check the edge on dark and light. (Magenta because the sprout is green.)

## Common failures and fixes

| What you see | Fix |
|---|---|
| Garbled or invented letters | Leave text out of the prompt and set it in PhotoCraft |
| Wrong product shape, label, or logo | Composite the user's photo or logo |
| Face changed after an edit | Keep only the edited area over the original |
| No room for the title | Say which part stays empty, what it looks like, and that nothing reaches into it |
| Extra or fused fingers | Wider shot or a simple hand pose |
| Clean picture orange or too dark | One main light with its side, "bright overall", "white is truly white" (`light.md`) |
| Campaign looks like a catalogue: beige, empty, could sell anything | The idea is missing: name, taste, scent or season as light, ground and three colours (`aim.md`) |
| Generic stock look | Count things, name what stays out, one real detail of the place |
| Composite looks pasted on | Contact shadow, matching light side, matching warmth, slightly softer cut-out edge |
