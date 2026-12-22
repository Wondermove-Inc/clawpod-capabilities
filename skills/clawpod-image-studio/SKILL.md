---
name: "clawpod-image-studio"
description: "Use when the user wants an image made or professionally edited: photos, illustrations, product shots, ads, thumbnails, posters, retouching, background removal, compositing, titles on images, or layered PSD files. For video use clawpod-video-studio."
---

# ClawPod Image Studio

Make the picture with `image_generate`, finish it in PhotoCraft (`photocraft-cli`, a layered photo editor on the agent image).

## Which tool does what

| Job | Tool |
|---|---|
| New picture, new scene, different style or pose | `image_generate` |
| Add, remove, or replace something large; extend a scene | `image_generate` with the picture as `image`, then keep only the changed area in PhotoCraft |
| Exact text, prices, dates, logos | PhotoCraft |
| New background or scene for the user's real product or person | Cut out of their own photo in PhotoCraft, scene from `image_generate`, composite in PhotoCraft |
| Color, light, sharpness, crop, small blemishes, shadows | PhotoCraft |
| Several sizes, print file, transparent PNG, editable PSD | PhotoCraft |

## Steps

1. **Settle the brief.** What it is for, final size, text that must appear, what must stay real (product, face, logo), look. Choose sensible values for what is missing and say what you chose. Ask only for something you cannot choose, such as which product photo to use.
2. **Generate.** Write the prompt with `references/prompting.md`. Leave `model` empty: the agent's configured image model is used; fill it in when the user names a model. Set `aspectRatio` to the final shape, and `resolution` to `2K` for anything that will be printed, cropped, or shown large. Leave empty space where text will go. For an open brief make 2 to 4 variants and pick one.
3. **Open the picture and look at it at full size**: subject, hands and faces, edges, stray letters, room for the text. Fix one named problem per attempt, either with a clearer prompt or by editing the best variant.
4. **Edit in PhotoCraft** with `references/photocraft.md`. Work in one folder in your workspace: copy the generated file there from the path in its result line, so later edits and `image_generate` references can read it. Save a `.psd` master with named layers, then export. After an AI edit of a supplied picture, mask it so only the requested area changes.
5. **Look again at the exported file**: text spelled exactly as given and easy to read at the size people will see it, cut-out edges clean, shadow under the object, light from one direction, nothing important cropped. Fix what you see.
6. **Deliver** the finished files at the sizes asked for, plus the `.psd` when the picture has text or layers someone may change later. In a room, show the final JPG or PNG in a chat card with the `a2ui-chat-cards` skill and attach the `.psd` or print file with `room_send` `files`. Drafts, green plates, and unused variants stay in your folder. Say in a line or two what was generated, what came from the user's own photo, and anything you chose for them.

## References

- `references/prompting.md`: prompt template, shapes and sizes by use, editing prompts, worked Korean briefs, common failures.
- `references/photocraft.md`: tested commands for cut-outs, compositing, titles, retouching, mockups, batches, other sizes, print.
- `references/imagemagick.md`: crop, title, logo, and export on the lite agent image, which has no PhotoCraft (`command -v photocraft-cli` prints nothing).

## When something is missing

- `image_generate` is not among your tools: no image model is set for this agent. Tell the user it is chosen in the portal, in the agent's image generation setting. Supplied pictures can still be edited in PhotoCraft.
- The provider refuses a prompt: pass on its reason and offer a version it accepts.
