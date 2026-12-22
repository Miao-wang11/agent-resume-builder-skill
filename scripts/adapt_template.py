"""Create an editable DOCX working copy of a user-provided template."""

from __future__ import annotations

import argparse
import re
import shutil
import tempfile
from pathlib import Path

from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt, RGBColor

from common import docx_text, read_json, word_backend, write_json
from inspect_template import inspect_docx, inspect_pdf


def pdf_color(value):
    if isinstance(value, (int, float)):
        value = [value] * 3
    if isinstance(value, (list, tuple)) and len(value) == 1:
        value = list(value) * 3
    if isinstance(value, (list, tuple)) and len(value) == 3:
        return "".join(f"{round(max(0, min(1, float(channel))) * 255):02X}" for channel in value)
    return None


def font_family(name):
    font = str(name).split("+")[-1]
    if font.startswith("MicrosoftYaHei"):
        return "Microsoft YaHei"
    if font.startswith("TimesNewRoman"):
        return "Times New Roman"
    if font.startswith("Arial") or font.startswith("Symbol"):
        return "Arial"
    return re.sub(r"[-,]?(?:BoldItalic|Bold|Italic|Regular|MT|PSMT)$", "", font)


def bottom_border(paragraph, rule):
    borders = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    values = {"val": "single", "sz": str(max(2, min(24, round((rule["bottom"] - rule["top"]) * 8)))),
              "space": "2", "color": pdf_color(rule.get("non_stroking_color") or rule.get("stroking_color")) or "000000"}
    for key, value in values.items():
        bottom.set(qn(f"w:{key}"), value)
    borders.append(bottom)
    paragraph._p.get_or_add_pPr().append(borders)


def reconstruct_layout(profile, target):
    """Reconstruct text lines as editable paragraphs; visual review is required.

    The layout profile may also be created by the agent from an image-only PDF.
    Each page has width, height and words (text, x0, x1, top, bottom, size, fontname).
    Native Word PDF conversion is preferable for complex layouts with graphics.
    """
    document = Document()
    for page_index, page in enumerate(profile["pages"]):
        words = sorted(page["words"], key=lambda word: (word["top"], word["x0"]))
        if not words:
            raise ValueError(f"Page {page_index + 1} has no text geometry. Supply an OCR/visual layout profile.")
        section = document.sections[0] if page_index == 0 else document.add_section()
        section.page_width = Pt(page["width"])
        section.page_height = Pt(page["height"])
        rules = [rule for rule in page.get("rectangles", []) + page.get("lines", [])
                 if rule["bottom"] - rule["top"] <= 3 and rule["x1"] - rule["x0"] >= page["width"] * 0.5]
        left = max(0, min([word["x0"] for word in words] + [rule["x0"] for rule in rules]))
        top = max(0, words[0]["top"] - float(words[0].get("size", 10)) * 0.5)
        right = max(0, page["width"] - max([word["x1"] for word in words] + [rule["x1"] for rule in rules]))
        section.left_margin = Pt(left)
        section.right_margin = Pt(right)
        section.top_margin = Pt(top)
        section.bottom_margin = Pt(12)
        rows = []
        for word in words:
            if not rows or abs(word["top"] - rows[-1][0]["top"]) > 3:
                rows.append([word])
            else:
                rows[-1].append(word)
        previous_top = None
        previous_height = 0
        for row_index, row in enumerate(rows):
            row.sort(key=lambda word: word["x0"])
            paragraph = document.add_paragraph()
            formatting = paragraph.paragraph_format
            formatting.left_indent = Pt(max(0, row[0]["x0"] - left))
            row_top = min(word["top"] for word in row)
            row_bottom = max(word["bottom"] for word in row)
            line_height = max(float(word.get("size", 10)) for word in row) * 1.25
            formatting.space_before = Pt(0 if previous_top is None else max(0, row_top - previous_top - previous_height))
            formatting.space_after = Pt(0)
            formatting.line_spacing = Pt(line_height)
            next_top = min(word["top"] for word in rows[row_index + 1]) if row_index + 1 < len(rows) else page["height"]
            rule = next((rule for rule in rules if row_bottom <= rule["top"] < next_top), None)
            if rule:
                bottom_border(paragraph, rule)
            for index, word in enumerate(row):
                if index:
                    gap = word["x0"] - row[index - 1]["x1"]
                    if gap > 12:
                        formatting.tab_stops.add_tab_stop(Pt(word["x0"] - left))
                        paragraph.add_run("\t")
                    elif gap > 1:
                        paragraph.add_run(" ")
                run = paragraph.add_run(word["text"])
                font_name = str(word.get("fontname", "Arial"))
                font = font_family(font_name)
                run.font.name = font
                run._element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), font)
                run.font.size = Pt(float(word.get("size", 10)))
                run.bold = "bold" in font_name.lower()
                run.italic = "italic" in font_name.lower()
                color = pdf_color(word.get("non_stroking_color"))
                if color:
                    run.font.color.rgb = RGBColor.from_string(color)
            previous_top = row_top
            previous_height = line_height
    document.save(target)


def adapt(source, output, method="word", layout=None):
    source = Path(source).resolve()
    output = Path(output).resolve()
    if output.exists():
        raise FileExistsError(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="resume-adapt-", dir=output.parent) as directory:
        candidate = Path(directory) / "template.docx"
        if source.suffix.lower() == ".docx":
            shutil.copy2(source, candidate)
            renderer = "Original DOCX"
        elif source.suffix.lower() == ".pdf":
            if method == "word":
                renderer = word_backend("pdf-to-docx", source, candidate, "word")
            else:
                profile = read_json(layout) if layout else inspect_pdf(source)
                reconstruct_layout(profile, candidate)
                renderer = "Editable text-layout reconstruction"
        else:
            raise ValueError("Template must be DOCX or PDF.")
        if not docx_text(candidate).strip():
            raise ValueError("Adapted template has no editable text; use a visual/OCR layout instead.")
        shutil.copy2(candidate, output)
    return renderer


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("template", type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--inspect", type=Path, help="Record stable IDs for the adapted Word document.")
    parser.add_argument("--method", choices=("word", "layout"), default="word")
    parser.add_argument("--layout", type=Path, help="Agent-created PDF/OCR geometry profile for the layout method.")
    args = parser.parse_args()
    renderer = adapt(args.template, args.output, args.method, args.layout)
    if args.inspect:
        report = inspect_docx(args.output)
        report["adapted_with"] = renderer
        write_json(args.inspect, report)
    print(f"Editable template created with {renderer}: {args.output}")


if __name__ == "__main__":
    main()
