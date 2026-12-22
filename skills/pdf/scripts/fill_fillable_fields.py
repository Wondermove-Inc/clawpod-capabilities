import json
import sys

from pypdf import PdfReader, PdfWriter
from pypdf.generic import ArrayObject, NameObject

from extract_form_field_info import get_field_info, get_full_annotation_field_id
from text_overlay import check_visible, needs_cjk_font, stamp




def fill_pdf_fields(input_pdf_path: str, fields_json_path: str, output_pdf_path: str, keep_fields: bool = False):
    with open(fields_json_path) as f:
        fields = json.load(f)
    reader = PdfReader(input_pdf_path)

    # Advisory only: problems are printed as WARNINGs and the fill goes ahead.
    field_info = get_field_info(reader)
    fields_by_ids = {f["field_id"]: f for f in field_info}
    known = []
    for field in fields:
        existing_field = fields_by_ids.get(field["field_id"])
        if not existing_field:
            print(f"WARNING: `{field['field_id']}` is not a field in this PDF; skipped")
            continue
        if field["page"] != existing_field["page"]:
            print(f"WARNING: `{field['field_id']}` is on page {existing_field['page']}, not {field['page']}; using page {existing_field['page']}")
            field = {**field, "page": existing_field["page"]}
        if "value" in field:
            err = validation_error_for_field_value(existing_field, field["value"])
            if err:
                print(err.replace("ERROR:", "WARNING:", 1) + "; set as given")
        known.append(field)
    fields = known
    fields_by_page = {}
    for field in fields:
        if "value" in field:
            fields_by_page.setdefault(field["page"], {})[field["field_id"]] = field["value"]

    # Form fonts (Helvetica) have no Hangul: a Korean value is stored but drawn blank or as boxes. Unless
    # --keep-fields, once any text or choice value needs a Korean font, every filled text and choice field is
    # drawn as page text in that font and flattened (one look, every value fit-checked and read back);
    # checkboxes and radios stay fillable.
    def shown(field):  # what the viewer would display: a choice shows its option text, not its export value
        info = fields_by_ids[field["field_id"]]
        if info["type"] == "choice":
            return next((o["text"] for o in info["choice_options"] if o["value"] == field["value"]), field["value"])
        return field["value"]

    filled = {f["field_id"]: f for f in fields if fields_by_ids[f["field_id"]]["type"] in ("text", "choice") and f.get("value")}
    candidates = {k: f for k, f in filled.items() if needs_cjk_font(shown(f))}
    flatten = filled if candidates and not keep_fields else {}
    writer = PdfWriter(clone_from=reader)
    for page, field_values in fields_by_page.items():
        kept = {k: v for k, v in field_values.items() if k not in flatten}
        if kept:
            writer.update_page_form_field_values(writer.pages[page - 1], kept, auto_regenerate=False)
    if flatten:
        all_fields = reader.get_fields()
        items = []
        for field_id, field in flatten.items():
            rect = [float(v) for v in fields_by_ids[field_id]["rect"]]
            multiline = bool(int(all_fields[field_id].get("/Ff", 0)) & (1 << 12)) and fields_by_ids[field_id]["type"] == "text"
            size = font_size_from_da(reader, field_id) or (10.0 if multiline else min(12.0, (rect[3] - rect[1]) * 0.6))
            items.append((field["page"] - 1, rect, shown(field), size, "000000", multiline))
        stamp(writer, items)
        drop_fields(writer, set(flatten))
        print(f"Flattened {len(flatten)} filled text/choice fields (drawn as page text in a Korean font because "
              f"{sorted(candidates)} need Hangul the form's own font lacks): {sorted(flatten)}. Tell the user these are no longer editable.")
    elif candidates:
        print(f"WARNING --keep-fields: {sorted(candidates)} hold non-Latin values that many viewers draw blank "
              "with the form's font. Render the output and look; drop --keep-fields if they are blank.")

    # Asking the viewer to redraw every field also redraws ticks and radio dots, which poppler-based viewers then show
    # empty. Only a Korean value left in its field needs it (Acrobat then finds a font); all others are already drawn.
    if candidates and keep_fields:
        writer.set_need_appearances_writer(True)

    with open(output_pdf_path, "wb") as f:
        writer.write(f)
    if flatten:
        check_visible(output_pdf_path, [shown(f) for f in flatten.values()])
    print(f"Wrote {output_pdf_path}; optionally render it (pdftoppm -png -r 100) for a look")


def font_size_from_da(reader, field_id):
    field = reader.get_fields().get(field_id, {})
    da = field.get("/DA") or reader.trailer["/Root"].get("/AcroForm", {}).get("/DA", "")
    parts = str(da).split()
    size = float(parts[parts.index("Tf") - 1]) if "Tf" in parts else 0.0
    return size or None


def drop_fields(writer, names):
    keep = lambda ref: get_full_annotation_field_id(ref.get_object()) not in names
    for page in writer.pages:
        if "/Annots" in page:
            page[NameObject("/Annots")] = ArrayObject([a for a in page["/Annots"] if keep(a)])

    def prune(refs):
        for ref in refs:
            obj = ref.get_object()
            if "/Kids" in obj:
                obj[NameObject("/Kids")] = prune(obj["/Kids"])
        return ArrayObject([ref for ref in refs if keep(ref)])

    acroform = writer._root_object["/AcroForm"].get_object()
    acroform[NameObject("/Fields")] = prune(acroform["/Fields"])


def validation_error_for_field_value(field_info, field_value):
    field_type = field_info["type"]
    field_id = field_info["field_id"]
    if field_type == "checkbox":
        checked_val = field_info["checked_value"]
        unchecked_val = field_info["unchecked_value"]
        if field_value != checked_val and field_value != unchecked_val:
            return f'ERROR: Invalid value "{field_value}" for checkbox field "{field_id}". The checked value is "{checked_val}" and the unchecked value is "{unchecked_val}"'
    elif field_type == "radio_group":
        option_values = [opt["value"] for opt in field_info["radio_options"]]
        if field_value not in option_values:
            return f'ERROR: Invalid value "{field_value}" for radio group field "{field_id}". Valid values are: {option_values}' 
    elif field_type == "choice":
        choice_values = [opt["value"] for opt in field_info["choice_options"]]
        if field_value not in choice_values:
            return f'ERROR: Invalid value "{field_value}" for choice field "{field_id}". Valid values are: {choice_values}'
    return None


def monkeypatch_pydpf_method():
    from pypdf.generic import DictionaryObject
    from pypdf.constants import FieldDictionaryAttributes

    original_get_inherited = DictionaryObject.get_inherited

    def patched_get_inherited(self, key: str, default = None):
        result = original_get_inherited(self, key, default)
        if key == FieldDictionaryAttributes.Opt:
            if isinstance(result, list) and all(isinstance(v, list) and len(v) == 2 for v in result):
                result = [r[0] for r in result]
        return result

    DictionaryObject.get_inherited = patched_get_inherited


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "--keep-fields"]
    if len(args) != 3:
        print("Usage: fill_fillable_fields.py [input pdf] [field_values.json] [output pdf] [--keep-fields]")
        sys.exit(1)
    monkeypatch_pydpf_method()
    fill_pdf_fields(*args, keep_fields="--keep-fields" in sys.argv[1:])
