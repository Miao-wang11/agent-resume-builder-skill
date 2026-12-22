"""Strictly check staged DOCX/PDF pairs and publish only reviewed, verified files."""

from __future__ import annotations

import argparse
import re
import shutil
import tempfile
import unicodedata
import zipfile
from pathlib import Path
from xml.etree import ElementTree

import pdfplumber
from PIL import Image, ImageChops
from docx import Document

from common import docx_contains_image, docx_text, document_paragraphs, normalize, paragraph_text, read_json, render_pdf, sha256, word_backend, write_json


def pdf_content(path):
    texts, sizes, errors = [], [], []
    with pdfplumber.open(path) as document:
        for index, page in enumerate(document.pages, 1):
            text = page.extract_text() or ""
            texts.append(text)
            sizes.append([round(float(page.width), 2), round(float(page.height), 2)])
            if not normalize(text):
                errors.append(f"PDF page {index} has no extractable text.")
            if "\ufffd" in text or re.search(r"\(cid:\d+\)", text):
                errors.append(f"PDF page {index} contains unreadable extracted characters.")
            if any(float(c["x0"]) < -0.5 or float(c["x1"]) > float(page.width) + 0.5
                   or float(c["top"]) < -0.5 or float(c["bottom"]) > float(page.height) + 0.5 for c in page.chars):
                errors.append(f"PDF page {index} has text outside its page bounds.")
    return "\n".join(texts), sizes, errors


def editable_document_errors(path):
    errors = []
    ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
    val = "{%s}val" % ns["w"]
    enforcement = "{%s}enforcement" % ns["w"]
    with zipfile.ZipFile(path) as package:
        if "word/settings.xml" in package.namelist():
            settings = ElementTree.fromstring(package.read("word/settings.xml"))
            protection = settings.find("w:documentProtection", ns)
            if protection is not None and protection.get(enforcement) not in (None, "0", "false", "off"):
                errors.append("DOCX has enforced editing protection.")
        for name in package.namelist():
            if re.match(r"word/(document|header\d+|footer\d+)\.xml$", name):
                root = ElementTree.fromstring(package.read(name))
                for lock in root.findall(".//w:sdtPr/w:lock", ns):
                    if lock.get(val) in ("contentLocked", "sdtContentLocked"):
                        errors.append(f"DOCX contains locked editable content in {name}.")
    if not normalize(docx_text(path)):
        errors.append("DOCX contains no editable resume text.")
    return errors


def hidden_template_errors(path, forbidden):
    errors = []
    with zipfile.ZipFile(path) as package:
        for name in package.namelist():
            if not name.endswith((".xml", ".rels")):
                continue
            root = ElementTree.fromstring(package.read(name))
            values = list(root.itertext())
            values.extend(str(value) for node in root.iter() for value in node.attrib.values())
            for value in forbidden:
                if normalize(value) and any(normalize(value) in normalize(part) for part in values):
                    errors.append(f"Unreplaced example data in DOCX metadata or XML ({name}): {value!r}")
    return list(dict.fromkeys(errors))


def unapproved_paragraphs(path, expected, allowed):
    approved = sorted({normalize(text) for text in expected + allowed if normalize(text)}, key=len, reverse=True)
    leftovers = []
    for identifier, paragraph in document_paragraphs(Document(path)).items():
        text = paragraph_text(paragraph)
        remaining = normalize(text)
        for phrase in approved:
            remaining = remaining.replace(phrase, "")
        remaining = "".join(c for c in remaining if not unicodedata.category(c).startswith(("P", "S")))
        if remaining:
            leftovers.append(f"Unapproved content in {identifier}: {text!r}")
    return leftovers


def compare_images(first, second):
    if len(first) != len(second):
        return ["Re-rendered DOCX and final PDF have different page counts."]
    errors = []
    for number, (left, right) in enumerate(zip(first, second), 1):
        with Image.open(left) as a, Image.open(right) as b:
            if a.size != b.size or ImageChops.difference(a.convert("RGB"), b.convert("RGB")).getbbox() is not None:
                errors.append(f"Page {number} differs from an independent rendering of the final DOCX.")
    return errors


def record_file(path):
    return {"path": str(Path(path).resolve()), "sha256": sha256(path)}


def check(work_dir, max_pages, reference=None):
    work = Path(work_dir).resolve()
    docx, pdf = work / "candidate.docx", work / "candidate.pdf"
    content = read_json(work / "content-check.json")
    expected = content["expected"]
    allowed = content["allowed_static_text"]
    forbidden = content["forbidden_text"]
    reference = reference or content.get("reference")
    engine = "word" if content["engine"] == "Microsoft Word" else "libreoffice"
    qa = Path(tempfile.mkdtemp(prefix="qa-", dir=work))
    report_path = qa / "validation.json"
    errors = editable_document_errors(docx)
    if content.get("photo_sha256") and not docx_contains_image(docx, content["photo_sha256"]):
        errors.append("The approved user photo is missing from the DOCX.")
    errors.extend(hidden_template_errors(docx, forbidden))
    word_text = normalize(docx_text(docx))
    pdf_text, sizes, pdf_errors = pdf_content(pdf)
    errors.extend(pdf_errors)
    pdf_text = normalize(pdf_text)
    for value in expected:
        for name, text in (("DOCX", word_text), ("PDF", pdf_text)):
            if normalize(value) not in text:
                errors.append(f"Missing approved content in {name}: {value!r}")
    for value in forbidden:
        if normalize(value) and (normalize(value) in word_text or normalize(value) in pdf_text):
            errors.append(f"Unreplaced template content: {value!r}")
    if re.search(r"\{\{[^{}]+\}\}", word_text):
        errors.append("DOCX contains unresolved template placeholders.")
    errors.extend(unapproved_paragraphs(docx, expected, allowed))
    paragraphs = [normalize(paragraph_text(p)).strip(":：") for p in document_paragraphs(Document(docx)).values()]
    for title in content.get("section_titles", []):
        if title not in content.get("inline_section_titles", []) and normalize(title).strip(":：") not in paragraphs:
            errors.append(f"Section heading is not a distinct paragraph: {title!r}")
    if not 1 <= len(sizes) <= max_pages:
        errors.append(f"PDF page count {len(sizes)} is outside the allowed range of 1–{max_pages}.")

    independent = qa / "word-render.pdf"
    files = []
    try:
        rendering_engine = word_backend("docx-to-pdf", docx, independent, engine)
        _, word_sizes, word_errors = pdf_content(independent)
        errors.extend(word_errors)
        if sizes != word_sizes:
            errors.append("DOCX and PDF page sizes or counts differ.")
        final_images = render_pdf(pdf, qa / "final-pages")
        word_images = render_pdf(independent, qa / "word-pages")
        files.extend(final_images + word_images)
        errors.extend(compare_images(final_images, word_images))
        if reference:
            reference = Path(reference).resolve()
            if reference.suffix.lower() == ".docx":
                reference_pdf = qa / "reference.pdf"
                word_backend("docx-to-pdf", reference, reference_pdf, engine)
            else:
                reference_pdf = reference
            files.extend(render_pdf(reference_pdf, qa / "reference-pages"))
    except Exception as exc:
        rendering_engine = content["engine"]
        errors.append(f"Rendering failed: {exc}")
    report = {
        "passed": not errors, "errors": errors, "renderer": rendering_engine,
        "page_count": len(sizes), "page_sizes": sizes, "reference": str(reference) if reference else None,
        "artifacts": [record_file(docx), record_file(pdf)],
        "review_images": [record_file(path) for path in files],
        "content_check": record_file(work / "content-check.json"),
    }
    write_json(report_path, report)
    print(f"Automatic validation: {'PASS' if report['passed'] else 'FAIL'}; report: {report_path}")
    for message in errors:
        print("-", message)
    return report_path, report["passed"]


def publish(report_path, output_dir, name, visual_reviewed):
    if not visual_reviewed:
        raise ValueError("Review every final page and reference page visually before publication.")
    if not name or Path(name).name != name or name in (".", ".."):
        raise ValueError("Delivery name must be a single filename stem.")
    report = read_json(report_path)
    if not report.get("passed") or report.get("errors") or not report.get("review_images"):
        raise ValueError("Automatic validation must pass before publication.")
    records = report["artifacts"] + report["review_images"] + [report["content_check"]]
    for record in records:
        if sha256(record["path"]) != record["sha256"]:
            raise ValueError(f"Validated file has changed: {record['path']}; run validation again.")
    artifacts = {Path(record["path"]).suffix.lower(): Path(record["path"]) for record in report["artifacts"]}
    if set(artifacts) != {".docx", ".pdf"}:
        raise ValueError("Report must contain exactly a DOCX and a PDF.")
    destination = Path(output_dir).resolve()
    if destination.exists():
        raise FileExistsError(f"Choose a new delivery directory: {destination}")
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="resume-publish-", dir=destination.parent) as directory:
        staging = Path(directory) / "delivery"
        staging.mkdir()
        for suffix, source in artifacts.items():
            delivered = staging / f"{name}{suffix}"
            shutil.copy2(source, delivered)
            if sha256(delivered) != sha256(source):
                raise RuntimeError("Copied deliverable differs from validated artifact.")
        staging.rename(destination)
    print(f"Published verified PDF and editable DOCX: {destination}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    verify = commands.add_parser("check")
    verify.add_argument("--work-dir", required=True, type=Path)
    verify.add_argument("--max-pages", type=int, default=1,
                        help="Planned page limit (one by default; use the page limit agreed with the user after discussing trade-offs).")
    verify.add_argument("--reference", type=Path, help="Original PDF or DOCX template for side-by-side visual review.")
    deliver = commands.add_parser("publish")
    deliver.add_argument("--report", required=True, type=Path)
    deliver.add_argument("--output-dir", required=True, type=Path)
    deliver.add_argument("--name", default="简历")
    deliver.add_argument("--visual-reviewed", action="store_true")
    args = parser.parse_args()
    if args.command == "check":
        if args.max_pages < 1:
            parser.error("max-pages must be at least one.")
        _, passed = check(args.work_dir, args.max_pages, args.reference)
        if not passed:
            raise SystemExit(1)
    else:
        publish(args.report, args.output_dir, args.name, args.visual_reviewed)


if __name__ == "__main__":
    main()
