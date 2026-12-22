"""Inspect Word/PDF template structure to enable agent-created content mapping."""

from __future__ import annotations

import argparse
from pathlib import Path

import pdfplumber
from docx import Document
from docx.oxml.ns import qn

from common import W_T, document_paragraphs, document_story_parts, image_references, own_elements, paragraph_text, render_pdf, write_json


def inspect_docx(path):
    document = Document(path)
    sections = []
    for section in document.sections:
        sections.append({key: round(getattr(section, key).pt, 2) if getattr(section, key) else None
                         for key in ("page_width", "page_height", "top_margin", "bottom_margin", "left_margin", "right_margin")})
    paragraphs = []
    for identifier, paragraph in document_paragraphs(document).items():
        style = paragraph.find("w:pPr/w:pStyle", paragraph.nsmap)
        runs = []
        for index, node in enumerate(own_elements(paragraph, {W_T})):
            run = node.getparent()
            formatting = run.find("w:rPr", run.nsmap)
            runs.append({"index": index, "text": node.text or "",
                         "format": None if formatting is None else formatting.xml})
        paragraphs.append({"id": identifier, "text": paragraph_text(paragraph), "style": style.get(qn("w:val")) if style is not None else None,
                           "container": paragraph.getparent().tag.rsplit("}", 1)[-1], "runs": runs})
    hyperlinks = []
    images = []
    for part in document_story_parts(document).values():
        for identifier, rel in part.rels.items():
            if rel.is_external and rel.reltype.endswith("/hyperlink"):
                hyperlinks.append({"part": str(part.partname), "id": identifier, "target": rel.target_ref})
            if not rel.is_external and rel.reltype.endswith("/image"):
                refs = image_references(part, identifier)
                images.append({"part": str(part.partname), "id": identifier, "media": str(rel.target_part.partname),
                               "references": len(refs)})
    return {"type": "docx", "sections": sections, "paragraphs": paragraphs, "hyperlinks": hyperlinks, "images": images}


def inspect_pdf(path):
    pages = []
    with pdfplumber.open(path) as document:
        for page in document.pages:
            words = page.extract_words(extra_attrs=["fontname", "size", "non_stroking_color"], keep_blank_chars=False)
            pages.append({"number": page.page_number, "width": float(page.width), "height": float(page.height),
                          "text": page.extract_text() or "", "words": words,
                          "lines": [{k: line.get(k) for k in ("x0", "x1", "top", "bottom", "linewidth", "stroking_color")} for line in page.lines],
                          "rectangles": [{k: rect.get(k) for k in ("x0", "x1", "top", "bottom", "non_stroking_color")} for rect in page.rects],
                          "image_count": len(page.images), "requires_ocr": not bool(words)})
    return {"type": "pdf", "pages": pages}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("template", type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--preview-dir", type=Path, help="Render source PDF pages for visual/OCR inspection.")
    args = parser.parse_args()
    suffix = args.template.suffix.lower()
    if suffix == ".docx":
        result = inspect_docx(args.template)
    elif suffix == ".pdf":
        result = inspect_pdf(args.template)
        if args.preview_dir:
            result["preview_images"] = [str(p) for p in render_pdf(args.template, args.preview_dir)]
    else:
        parser.error("Template must be DOCX or PDF.")
    write_json(args.output, result)
    print(f"Template inspection written to {args.output}")


if __name__ == "__main__":
    main()
