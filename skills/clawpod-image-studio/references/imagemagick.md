# Finishing without PhotoCraft

The lite agent image has ImageMagick 6 (`convert`, `identify`, `montage`) and Noto Sans CJK KR, not PhotoCraft. It covers crop, titles, logos, and export. The result is one flat picture, so keep the generated original and these commands for later changes. Emoji: draw one as a picture with the Chromium recipe in `photocraft.md`. For cut-outs and retouching, ask `image_generate` for the edit, or say that an agent on the standard image can do it in layers.

```bash
# Crop to the target shape, then resize. -gravity moves the crop when the subject is off center.
convert photo.jpg -auto-orient -gravity center -crop 16:9 +repage -filter Lanczos -resize 1280x720! base.png

# Korean title: break lines yourself between words (\n), title and subtitle as one block.
convert -background none -fill '#FFFFFF' -font Noto-Sans-CJK-KR-Bold -pointsize 88 -interline-spacing 8 \
        label:'2027 연말정산\n달라지는 점' \
        \( -fill '#E6EEF8' -font Noto-Sans-CJK-KR -pointsize 40 label:'공제 한도 · 신고 일정 · 준비 서류' -gravity south -splice 0x28 \) \
        -gravity west -append textblock.png

# Darken the text side, then place the text.
convert base.png \( -size 720x800 gradient:'rgba(0,0,0,0.75)-rgba(0,0,0,0)' -rotate -90 \) -gravity west -composite \
        textblock.png -gravity west -geometry +64+0 -composite titled.png

# The user's logo, then export: JPEG for photos, WebP for the web.
convert titled.png \( logo.png -resize 200x \) -gravity southeast -geometry +48+40 -composite final.png
convert final.png -strip -colorspace sRGB -quality 88 final.jpg
convert final.png -strip -quality 82 final.webp

# Flat color background to transparent, for icons. The color is read from the corner.
convert plate.png -fuzz 25% -transparent "$(convert plate.png -format '%[pixel:p{3,3}]' info:)" -trim +repage icon.png
```
