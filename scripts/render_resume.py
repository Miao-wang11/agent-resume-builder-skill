"""Fill an editable Word template, then export a candidate PDF from that document."""

from __future__ import annotations

import argparse
from copy import deepcopy
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Mm, Pt, RGBColor
from PIL import Image

from common import W_T, docx_contains_image, document_paragraphs, document_story_parts, expected_text, image_references, load_resume, own_elements, paragraph_text, read_json, sha256, word_backend, write_json


def set_font(run, name="Microsoft YaHei", size=10, bold=False, color=None):
    run.font.name = name
    run._element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), name)
    run.font.size = Pt(size)
    run.bold = bold
    if color:
        run.font.color.rgb = RGBColor.from_string(color)


def paragraph_rule(paragraph):
    borders = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    for key, value in {"val": "single", "sz": "8", "space": "2", "color": "26428B"}.items():
        bottom.set(qn(f"w:{key}"), value)
    borders.append(bottom)
    paragraph._p.get_or_add_pPr().append(borders)


def basic_resume(data, output):
    """Editable A4 rendition of the bundled Basic Resume's simple design."""
    document = Document()
    section = document.sections[0]
    section.page_width, section.page_height = Mm(210), Mm(297)
    section.left_margin = section.right_margin = Mm(13)
    section.top_margin = section.bottom_margin = Mm(13)
    style = document.styles["Normal"]
    style.font.name = "Microsoft YaHei"
    style._element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), "Microsoft YaHei")
    style.font.size = Pt(10)
    style.paragraph_format.space_after = Pt(2)
    style.paragraph_format.line_spacing = 1.12

    usable_width = section.page_width - section.left_margin - section.right_margin
    if data.get("photo"):
        table = document.add_table(rows=1, cols=2)
        table.autofit = False
        photo_width = Mm(31)
        for column, width in zip(table.columns, (usable_width - photo_width, photo_width)):
            column.width = width
        left, right = table.rows[0].cells
        left.width, right.width = usable_width - photo_width, photo_width
        name = left.paragraphs[0]
        add_header_paragraph = left.add_paragraph
        photo_paragraph = right.paragraphs[0]
        photo_paragraph.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        with Image.open(data["photo"]) as photo:
            width, height = photo.size
        ratio = min(25 / width, 35 / height)
        photo_paragraph.add_run().add_picture(data["photo"], width=Mm(width * ratio), height=Mm(height * ratio))
    else:
        name = document.add_paragraph()
        add_header_paragraph = document.add_paragraph
    name.paragraph_format.space_after = Pt(3)
    set_font(name.add_run(data["name"]), size=20, bold=True)
    contact = [data.get(key, "") for key in ("phone", "email", "target", "location", "availability")]
    add_header_paragraph("  |  ".join(value for value in contact if value))
    if data.get("personal_details"):
        add_header_paragraph("  |  ".join(f"{detail['label']}：{detail['value']}" for detail in data["personal_details"]))

    def bullet(text):
        paragraph = document.add_paragraph(style="List Bullet")
        paragraph.paragraph_format.space_after = Pt(2)
        set_font(paragraph.add_run(text))

    for item in data["sections"]:
        title = document.add_paragraph()
        title.paragraph_format.space_before = Pt(6)
        title.paragraph_format.space_after = Pt(3)
        title.paragraph_format.keep_with_next = True
        set_font(title.add_run(item["title"]), size=11, bold=True, color="26428B")
        paragraph_rule(title)
        for text in item.get("bullets", []):
            bullet(text)
        for entry in item.get("entries", []):
            header = document.add_paragraph()
            header.paragraph_format.keep_with_next = bool(entry.get("subtitle") or entry.get("technology") or entry.get("description") or entry.get("bullets"))
            header.paragraph_format.tab_stops.add_tab_stop(usable_width, WD_TAB_ALIGNMENT.RIGHT)
            set_font(header.add_run(entry["title"]), bold=True)
            education = item["title"] in ("教育背景", "教育经历", "Education")
            if education and entry.get("subtitle"):
                set_font(header.add_run("  " + entry["subtitle"]))
            if entry.get("date"):
                set_font(header.add_run("\t" + entry["date"]))
            if entry.get("subtitle") and not education:
                document.add_paragraph(entry["subtitle"])
            if entry.get("technology"):
                document.add_paragraph("技术栈：" + entry["technology"])
            if entry.get("description"):
                document.add_paragraph(entry["description"])
            for text in entry.get("bullets", []):
                bullet(text)
    document.core_properties.author = data["name"]
    document.core_properties.title = data["name"] + " 简历"
    document.save(output)


def text_nodes(paragraph):
    return list(own_elements(paragraph, {W_T}))


def run_format(node):
    properties = node.getparent().find(qn("w:rPr"))
    return None if properties is None else str(properties.xml)


def set_node(node, text):
    node.text = text
    node.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")


def replace_span(paragraph, old, new):
    if not old or "\n" in new or "\t" in new:
        raise ValueError("Replacement needs nonempty old text and a single-line replacement.")
    nodes = text_nodes(paragraph)
    joined = "".join(node.text or "" for node in nodes)
    if joined.count(old) != 1:
        raise ValueError(f"Expected exactly one occurrence of {old!r} in {paragraph_text(paragraph)!r}")
    start = joined.index(old)
    end = start + len(old)
    offset = 0
    affected = []
    for node in nodes:
        length = len(node.text or "")
        if offset < end and offset + length > start:
            affected.append((node, max(0, start - offset), min(length, end - offset)))
        offset += length
    if len({run_format(node) for node, _, _ in affected}) > 1:
        raise ValueError("Replacement crosses independently formatted text; map each span separately.")
    for index, (node, left, right) in enumerate(affected):
        value = node.text or ""
        set_node(node, value[:left] + (new if index == 0 else "") + value[right:])


def replace_text(paragraph, value):
    old = paragraph_text(paragraph)
    if "\t" in old or "\n" in old:
        raise ValueError("Paragraph contains tabs or breaks; use span replacements to preserve its layout.")
    if old:
        replace_span(paragraph, old, value)
    elif value:
        run = OxmlElement("w:r")
        node = OxmlElement("w:t")
        set_node(node, value)
        run.append(node)
        paragraph.append(run)


def apply_edit(paragraph, edit):
    if "text" in edit:
        replace_text(paragraph, edit["text"])
    elif "replace" in edit:
        for replacement in edit["replace"]:
            replace_span(paragraph, replacement["old"], replacement["new"])
    else:
        raise ValueError("Mapping edit needs either text or replace.")


def remove_paragraph(paragraph):
    parent = paragraph.getparent()
    if parent.tag == qn("w:tc") and len(parent.findall(qn("w:p"))) == 1:
        replace_text(paragraph, "")
    else:
        parent.remove(paragraph)


def apply_mapping(template, mapping, output, data):
    document = Document(template)
    paragraphs = document_paragraphs(document)
    used = set()
    for operation in mapping.get("operations", []):
        if operation.get("op") == "repeat":
            ids = operation["ids"]
            if not ids or len(ids) != len(set(ids)) or used.intersection(ids):
                raise ValueError("Repeat IDs must be unique and unused.")
            originals = [paragraphs[identifier] for identifier in ids]
            parent = originals[0].getparent()
            start = parent.index(originals[0])
            if any(p.getparent() is not parent for p in originals) or list(parent)[start:start + len(originals)] != originals:
                raise ValueError("Repeat block must contain consecutive sibling paragraphs.")
            if any(any(p.iter(qn("w:drawing"))) or any(p.iter(qn("w:fldChar"))) for p in originals):
                raise ValueError("Repeat block contains a drawing or field; map it with a dedicated edit.")
            for copy_edits in operation["copies"]:
                if len(copy_edits) != len(originals):
                    raise ValueError("Each repeat copy must map every prototype paragraph.")
                for original, edit in zip(originals, copy_edits):
                    clone = deepcopy(original)
                    apply_edit(clone, edit)
                    originals[0].addprevious(clone)
            for original in originals:
                remove_paragraph(original)
            used.update(ids)
            continue

        identifier = operation["id"]
        if identifier in used:
            raise ValueError(f"Paragraph mapped twice: {identifier}")
        paragraph = paragraphs[identifier]
        used.add(identifier)
        if operation.get("delete"):
            remove_paragraph(paragraph)
        elif "lines" in operation:
            for line in operation["lines"]:
                clone = deepcopy(paragraph)
                replace_text(clone, line)
                paragraph.addprevious(clone)
            remove_paragraph(paragraph)
        else:
            apply_edit(paragraph, operation)
    parts = document_story_parts(document)
    for edit in mapping.get("hyperlinks", []):
        relationship = parts[edit["part"]].rels[edit["id"]]
        if not relationship.is_external or not relationship.reltype.endswith("/hyperlink") or relationship.target_ref != edit["old"]:
            raise ValueError("Hyperlink mapping does not match the inspected template.")
        relationship._target = edit["new"]
    if mapping.get("photo"):
        if not data.get("photo"):
            raise ValueError("Photo replacement requires an approved user photo in the resume data.")
        edit = mapping["photo"]
        part = parts[edit["part"]]
        refs = image_references(part, edit["id"])
        if len(refs) != 1:
            raise ValueError("Photo mapping must identify exactly one embedded image in the template.")
        new_id, _ = part.get_or_add_image(data["photo"])
        node, attribute = refs[0]
        node.set(attribute, new_id)
        if new_id != edit["id"]:
            part.drop_rel(edit["id"])
    for edit in mapping.get("remove_images", []):
        part = parts[edit["part"]]
        refs = image_references(part, edit["id"])
        if len(refs) != 1:
            raise ValueError("Image removal must identify exactly one embedded example image.")
        node, _ = refs[0]
        wrapper = next((ancestor for ancestor in node.iterancestors() if ancestor.tag in (qn("w:drawing"), qn("w:pict"))), None)
        if wrapper is None:
            raise ValueError("Image removal could not find its enclosing Word object.")
        if sum(child.tag in (qn("a:blip"), "{urn:schemas-microsoft-com:vml}imagedata") for child in wrapper.iter()) != 1:
            raise ValueError("Image object contains multiple images; adapt its structure explicitly.")
        wrapper.getparent().remove(wrapper)
        part.drop_rel(edit["id"])
    properties = document.core_properties
    properties.author = data["name"]
    properties.title = data["name"] + " 简历"
    properties.last_modified_by = data["name"]
    properties.subject = properties.keywords = properties.comments = properties.category = ""
    document.save(output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, required=True, help="Approved structured resume draft.")
    parser.add_argument("--work-dir", type=Path, required=True, help="New private staging directory, not the final delivery directory.")
    parser.add_argument("--template", type=Path, help="Editable DOCX template (adapt PDF first).")
    parser.add_argument("--mapping", type=Path, help="Agent-generated content mapping for an uploaded template.")
    parser.add_argument("--engine", choices=("auto", "word", "libreoffice"), default="auto")
    args = parser.parse_args()
    data = load_resume(args.data)
    if bool(args.template) != bool(args.mapping):
        parser.error("Custom templates require an agent-generated mapping; provide both --template and --mapping.")
    if args.template and args.template.suffix.lower() != ".docx":
        parser.error("Adapt PDF templates to editable DOCX before rendering.")
    work = args.work_dir.resolve()
    work.mkdir(parents=True, exist_ok=False)
    docx = work / "candidate.docx"
    pdf = work / "candidate.pdf"
    mapping = read_json(args.mapping) if args.mapping else {}
    if args.template:
        apply_mapping(args.template, mapping, docx, data)
    else:
        basic_resume(data, docx)
    photo_sha = sha256(data["photo"]) if data.get("photo") else None
    if photo_sha and not docx_contains_image(docx, photo_sha):
        raise ValueError("The approved user photo was not embedded. Adapt its image placement before exporting.")
    engine = word_backend("docx-to-pdf", docx, pdf, args.engine)
    write_json(work / "content-check.json", {
        "expected": expected_text(data), "allowed_static_text": mapping.get("allowed_static_text", []) + ["技术栈："],
        "forbidden_text": mapping.get("forbidden_text", []), "engine": engine,
        "section_titles": [section["title"] for section in data["sections"]],
        "inline_section_titles": mapping.get("inline_section_titles", []),
        "photo_sha256": photo_sha,
        "reference": str(args.template.resolve()) if args.template else None,
    })
    print(f"Staged DOCX and PDF with {engine}; run validate_resume.py check before delivery: {work}")


if __name__ == "__main__":
    main()
