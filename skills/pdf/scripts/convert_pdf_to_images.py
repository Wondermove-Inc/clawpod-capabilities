import os
import subprocess
import sys
from pathlib import Path


def convert(pdf_path, output_dir, max_dim=1000):
    # pdftoppm (poppler-utils) instead of pdf2image: same renderer, no extra Python package.
    os.makedirs(output_dir, exist_ok=True)
    prefix = Path(output_dir, "page")
    subprocess.run(["pdftoppm", "-png", "-scale-to", str(max_dim), pdf_path, str(prefix)], check=True)
    pages = sorted(Path(output_dir).glob("page-*.png"), key=lambda p: int(p.stem.split("-")[-1]))
    for i, image in enumerate(pages, start=1):
        target = Path(output_dir, f"page_{i}.png")
        image.replace(target)
        print(f"Saved page {i} as {target}")
    print(f"Converted {len(pages)} pages to PNG images (longest side {max_dim}px)")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("Usage: convert_pdf_to_images.py [input pdf] [output directory]")
        sys.exit(1)
    convert(sys.argv[1], sys.argv[2])
