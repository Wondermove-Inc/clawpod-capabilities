#!/usr/bin/env python3
"""Preview copy of a .docx with Malgun Gothic swapped for a font the renderer has, so the render shows real Korean
glyphs and bold. The delivered file keeps Malgun Gothic.
usage: python3 preview_font.py report.docx /tmp/preview.docx ["Noto Sans CJK KR"]"""
import sys, zipfile

src, dst = sys.argv[1], sys.argv[2]
face = sys.argv[3] if len(sys.argv) > 3 else "Noto Sans CJK KR"
with zipfile.ZipFile(src) as zin, zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as zout:
    for item in zin.infolist():
        data = zin.read(item)
        if item.filename.startswith("word/") and item.filename.endswith(".xml"):
            data = data.replace(b'"Malgun Gothic"', f'"{face}"'.encode())
        zout.writestr(item, data)
print(f"preview: {dst} ({face})")
