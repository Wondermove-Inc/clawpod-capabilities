# Finishing with ImageMagick

The agent image has ImageMagick 6 (`convert`, `identify`, `montage`). On ImageMagick 7 write `magick` instead of `convert`. Keep the generated original untouched; write every step to a new file. Check fonts with `convert -list font | grep CJK-KR` (expect `Noto-Sans-CJK-KR` and `Noto-Sans-CJK-KR-Bold`).

```bash
# 1. Crop to the target aspect (see the size table in prompting.md), then resize.
#    Move the crop with -gravity north/south/east/west when the subject is off-centre.
convert gen.png -gravity center -crop 1536x864+0+0 +repage -filter Lanczos -resize 1920x1080 hero.png

# 2. Korean text: break lines yourself at phrase boundaries (\n), never mid-word.
#    Build the title and subtitle as one block, then place it once.
convert -background none -fill '#FFFFFF' -font Noto-Sans-CJK-KR-Bold -pointsize 88 -interline-spacing 8 \
        label:'2027 연말정산\n달라지는 점' \
        \( -background none -fill '#E6EEF8' -font Noto-Sans-CJK-KR -pointsize 40 label:'공제 한도 · 신고 일정 · 준비 서류' \
           -gravity south -splice 0x28 \) \
        -gravity west -append textblock.png

# 3. Darken the text side so contrast stays at 4.5:1 or more, then place the text.
#    gradient runs top->bottom; -rotate -90 puts the dark edge on the left.
convert hero.png \( -size 1080x1100 gradient:'rgba(0,0,0,0.72)-rgba(0,0,0,0)' -rotate -90 \) -gravity west -composite \
        textblock.png -gravity west -geometry +96+0 -composite titled.png

# 4. Supplied logo or product photo (never a generated one).
convert titled.png \( logo.png -resize 240x \) -gravity southeast -geometry +64+56 -composite final.png

# 5. Export: strip metadata, sRGB. JPEG 85 for photos, WebP 82 for the web, PNG for transparency.
convert final.png -strip -colorspace sRGB -quality 85 final.jpg
convert final.png -strip -quality 82 final.webp
identify final.jpg final.webp
```

Other recipes:

- Upscale for print at most 1.5×: `convert in.png -filter Lanczos -resize 150% -unsharp 0x0.75+0.75+0.008 out.png`. Report when the print size needs more than that.
- Gentle colour fixes: `-modulate 100,108,100` (saturation +8%), `-level 2%,98%` (contrast), `-gamma 1.05`.
- Check a transparent PNG edge: `convert icon.png -background '#111111' -flatten dark.png` and `-background '#FFFFFF'` for light; open both.
- Quick side-by-side of variants: `montage v1.png v2.png v3.png -tile 3x -geometry 480x480+8+8 -background '#eeeeee' sheet.png`.

Open the finished file at full size. Check the text is crisp Hangul (not boxes), nothing important was cropped, the text sits on the empty area, and the export has the target pixel size (`identify`).
