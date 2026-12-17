import json
import sys

from pypdf import PdfReader, PdfWriter
from pypdf.annotations import FreeText

from text_overlay import check_visible, needs_cjk_font, off_page, stamp




def transform_from_image_coords(bbox, image_width, image_height, pdf_width, pdf_height):
    x_scale = pdf_width / image_width
    y_scale = pdf_height / image_height

    left = bbox[0] * x_scale
    right = bbox[2] * x_scale

    top = pdf_height - (bbox[1] * y_scale)
    bottom = pdf_height - (bbox[3] * y_scale)

    return left, bottom, right, top


def transform_from_pdf_coords(bbox, pdf_height):
    left = bbox[0]
    right = bbox[2]

    pypdf_top = pdf_height - bbox[1]      
    pypdf_bottom = pdf_height - bbox[3]   

    return left, pypdf_bottom, right, pypdf_top


def fill_pdf_form(input_pdf_path, fields_json_path, output_pdf_path):
    
    with open(fields_json_path, "r") as f:
        fields_data = json.load(f)
    
    reader = PdfReader(input_pdf_path)
    writer = PdfWriter()
    
    writer.append(reader)
    
    pdf_dimensions = {}
    for i, page in enumerate(reader.pages):
        mediabox = page.mediabox
        pdf_dimensions[i + 1] = [mediabox.width, mediabox.height]
    
    entries, items, annotations = [], [], 0
    for field in fields_data["form_fields"]:
        page_num = field["page_number"]

        page_info = next(p for p in fields_data["pages"] if p["page_number"] == page_num)
        pdf_width, pdf_height = pdf_dimensions[page_num]

        if "pdf_width" in page_info:
            transformed_entry_box = transform_from_pdf_coords(
                field["entry_bounding_box"],
                float(pdf_height)
            )
        else:
            image_width = page_info["image_width"]
            image_height = page_info["image_height"]
            transformed_entry_box = transform_from_image_coords(
                field["entry_bounding_box"],
                image_width, image_height,
                float(pdf_width), float(pdf_height)
            )

        if "entry_text" not in field or "text" not in field["entry_text"]:
            continue
        entry_text = field["entry_text"]
        text = entry_text["text"]
        if not text:
            continue
        if off_page(writer.pages[page_num - 1], transformed_entry_box):
            sys.exit(f"ERROR: entry box for {field.get('description', text)!r} is outside page {page_num}; fix its coordinates")
        font_size = entry_text.get("font_size", 14)
        font_color = entry_text.get("font_color", "000000")
        multiline = (transformed_entry_box[3] - transformed_entry_box[1]) > font_size * 2.6
        entries.append((page_num - 1, transformed_entry_box, text, font_size, font_color, multiline, entry_text.get("font", "Arial")))

    # FreeText annotations use the viewer's Latin font (Arial) and carry no appearance stream: Hangul is invisible,
    # and next to stamped Korean text some viewers drop or misplace them. So if any entry needs a Korean font,
    # every entry is drawn as page text in that font; Latin-only forms keep annotations.
    stamp_all = any(needs_cjk_font(e[2]) for e in entries)
    for page_index, box, text, font_size, font_color, multiline, font in entries:
        if stamp_all:
            items.append((page_index, box, text, font_size, font_color, multiline))
            continue
        annotation = FreeText(
            text=text,
            rect=box,
            font=font,
            font_size=f"{font_size}pt",
            font_color=font_color,
            border_color=None,
            background_color=None,
        )
        writer.add_annotation(page_number=page_index, annotation=annotation)
        annotations += 1

    if items:
        stamp(writer, items)
    with open(output_pdf_path, "wb") as output:
        writer.write(output)

    if items:
        check_visible(output_pdf_path, [item[2] for item in items])
    print(f"Filled {output_pdf_path}: {annotations} text annotations, {len(items)} entries drawn as page text "
          "in a Korean font. Render it (pdftoppm -png -r 100) and look before delivering")


if __name__ == "__main__":
    if len(sys.argv) != 4:
        print("Usage: fill_pdf_form_with_annotations.py [input pdf] [fields.json] [output pdf]")
        sys.exit(1)
    input_pdf = sys.argv[1]
    fields_json = sys.argv[2]
    output_pdf = sys.argv[3]
    
    fill_pdf_form(input_pdf, fields_json, output_pdf)
