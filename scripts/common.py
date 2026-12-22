"""Shared data, OOXML and rendering helpers for the resume builder."""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
import unicodedata
from pathlib import Path

from docx import Document
from docx.oxml.ns import qn
from PIL import Image


HERE = Path(__file__).resolve().parent
W_P = qn("w:p")
W_T = qn("w:t")
W_TAB = qn("w:tab")
W_BR = qn("w:br")


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def normalize(text):
    return "".join(unicodedata.normalize("NFKC", text).split())


def sha256(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def docx_contains_image(path, image_sha):
    """Check that the approved original photo is referenced and embedded in the DOCX."""
    document = Document(path)
    return any(not rel.is_external and rel.reltype.endswith("/image")
               and image_references(part, identifier)
               and hashlib.sha256(rel.target_part.blob).hexdigest() == image_sha
               for part in document_story_parts(document).values()
               for identifier, rel in part.rels.items())


def load_resume(path):
    data = read_json(path)
    if not isinstance(data, dict):
        raise ValueError("Resume data must be a JSON object.")
    for field in ("name", "phone", "email"):
        if not isinstance(data.get(field), str) or not data[field].strip():
            raise ValueError(f"Missing required resume field: {field}")
    for field in ("location", "target", "availability"):
        if not isinstance(data.get(field, ""), str):
            raise ValueError(f"{field} must be a string.")
    details = data.get("personal_details", [])
    if not isinstance(details, list):
        raise ValueError("personal_details must be a list of approved label/value fields.")
    for detail in details:
        if not isinstance(detail, dict) or any(not isinstance(detail.get(key), str) or not detail[key].strip() for key in ("label", "value")):
            raise ValueError("Every personal detail must have a nonempty label and value.")
    if len({detail["label"] for detail in details}) != len(details):
        raise ValueError("Personal detail labels must be unique.")
    photo = data.get("photo")
    if photo is not None:
        if not isinstance(photo, str) or not photo.strip():
            raise ValueError("photo must be a path to the user's approved portrait.")
        photo_path = (Path(path).resolve().parent / photo).resolve()
        with Image.open(photo_path) as image:
            if image.format not in ("PNG", "JPEG"):
                raise ValueError("Resume photo must be a PNG or JPEG image.")
            image.verify()
        data["photo"] = str(photo_path)
    sections = data.get("sections")
    if not isinstance(sections, list) or not sections:
        raise ValueError("sections must contain at least one section.")
    for section in sections:
        if not isinstance(section, dict) or not isinstance(section.get("title"), str) or not section["title"].strip():
            raise ValueError("Every section needs a nonempty title.")
        entries = section.get("entries", [])
        bullets = section.get("bullets", [])
        if not isinstance(entries, list) or not isinstance(bullets, list) or not (entries or bullets):
            raise ValueError(f"Section {section['title']} needs entries or bullets.")
        for bullet in bullets:
            if not isinstance(bullet, str) or not bullet.strip():
                raise ValueError("Section bullets must be nonempty strings.")
        for entry in entries:
            if not isinstance(entry, dict) or not isinstance(entry.get("title"), str) or not entry["title"].strip():
                raise ValueError("Every entry needs a nonempty title.")
            for field in ("subtitle", "date", "technology", "description"):
                if not isinstance(entry.get(field, ""), str):
                    raise ValueError(f"Entry {field} must be a string.")
            if not isinstance(entry.get("bullets", []), list):
                raise ValueError("Entry bullets must be a list.")
            for bullet in entry.get("bullets", []):
                if not isinstance(bullet, str) or not bullet.strip():
                    raise ValueError("Entry bullets must be nonempty strings.")
    return data


def expected_text(data):
    """Every nonempty content value in the approved draft must survive rendering."""
    values = [data.get(key, "") for key in ("name", "phone", "email", "location", "target", "availability")]
    for detail in data.get("personal_details", []):
        values.extend((detail["label"], detail["value"]))
    for section in data["sections"]:
        values.append(section["title"])
        values.extend(section.get("bullets", []))
        for entry in section.get("entries", []):
            values.extend(entry.get(key, "") for key in ("title", "subtitle", "date", "technology", "description"))
            values.extend(entry.get("bullets", []))
    return list(dict.fromkeys(value.strip() for value in values if value.strip()))


def own_elements(paragraph, tags):
    """Exclude nested text-box paragraphs when reading an outer paragraph."""
    for node in paragraph.iter():
        if node.tag in tags and node.getparent().tag == qn("w:r"):
            parents = node.iterancestors(W_P)
            if next(parents, None) is paragraph:
                yield node


def paragraph_text(paragraph):
    chunks = []
    for node in own_elements(paragraph, {W_T, W_TAB, W_BR}):
        if node.tag == W_T:
            chunks.append(node.text or "")
        elif node.tag == W_TAB:
            chunks.append("\t")
        else:
            chunks.append("\n")
    return "".join(chunks)


def document_paragraphs(document):
    """Stable IDs cover body, tables, text boxes, and linked headers/footers."""
    roots = [("body", document.element.body)]
    parts = {}
    for relationship in document.part.rels.values():
        if relationship.reltype.endswith(("/header", "/footer")) and not relationship.is_external:
            part = relationship.target_part
            parts[Path(str(part.partname)).stem] = part.element
    roots.extend(sorted(parts.items()))
    return {
        f"{name}:{index}": paragraph
        for name, root in roots
        for index, paragraph in enumerate(root.iter(W_P))
    }


def document_story_parts(document):
    parts = {str(document.part.partname): document.part}
    for relationship in document.part.rels.values():
        if not relationship.is_external and relationship.reltype.endswith(("/header", "/footer")):
            part = relationship.target_part
            parts[str(part.partname)] = part
    return parts


def image_references(part, identifier):
    """Find visible embedded image references for DrawingML and legacy VML."""
    refs = []
    for node in part.element.iter():
        if node.tag == qn("a:blip") and node.get(qn("r:embed")) == identifier:
            refs.append((node, qn("r:embed")))
        elif node.tag == "{urn:schemas-microsoft-com:vml}imagedata" and node.get(qn("r:id")) == identifier:
            refs.append((node, qn("r:id")))
    return refs


def docx_text(path):
    document = Document(path)
    return "\n".join(paragraph_text(p) for p in document_paragraphs(document).values())


def libreoffice_executable():
    executable = shutil.which("soffice") or shutil.which("libreoffice")
    if executable:
        return executable
    if sys.platform == "win32":
        for variable in ("ProgramFiles", "ProgramFiles(x86)", "ProgramW6432"):
            root = os.environ.get(variable)
            if root:
                candidate = Path(root) / "LibreOffice" / "program" / "soffice.com"
                if candidate.is_file():
                    return str(candidate)
                if candidate.with_suffix(".exe").is_file():
                    return str(candidate.with_suffix(".exe"))
    elif sys.platform == "darwin":
        candidate = Path("/Applications/LibreOffice.app/Contents/MacOS/soffice")
        if candidate.is_file():
            return str(candidate)
    return None


def word_backend(operation, source, output, engine="auto"):
    source = Path(source).resolve()
    output = Path(output).resolve()
    if source == output:
        raise ValueError("Source and output must be different files.")
    output.parent.mkdir(parents=True, exist_ok=True)
    if output.exists():
        raise FileExistsError(output)

    if engine not in ("auto", "word", "libreoffice"):
        raise ValueError(f"Unknown renderer: {engine}")
    word_error = "Microsoft Word automation requires PowerShell on Windows."
    if engine in ("auto", "word"):
        powershell = shutil.which("pwsh") or shutil.which("powershell.exe")
        if sys.platform == "win32" and powershell:
            try:
                result = subprocess.run(
                    [powershell, "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass",
                     "-File", str(HERE / "word_backend.ps1"), operation, str(source), str(output)],
                    capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120,
                )
                if result.returncode == 0 and output.is_file() and output.stat().st_size:
                    return "Microsoft Word"
                word_error = (result.stderr or result.stdout).strip() or "Word produced no output."
            except subprocess.TimeoutExpired:
                word_error = "Microsoft Word export/conversion timed out."
        if engine == "word" or operation == "pdf-to-docx":
            raise RuntimeError(f"Microsoft Word automation failed: {word_error}")

    if operation != "docx-to-pdf":
        raise RuntimeError("PDF-to-DOCX requires Microsoft Word or an explicitly reconstructed DOCX.")
    executable = libreoffice_executable()
    if not executable:
        message = "LibreOffice was not found. A working Microsoft Word or LibreOffice renderer is required."
        if engine == "auto":
            message += f" Word: {word_error}"
        raise RuntimeError(message)
    import tempfile

    with tempfile.TemporaryDirectory(prefix="resume-lo-") as directory:
        temporary = Path(directory)
        profile = (temporary / "profile").as_uri()
        result = subprocess.run(
            [executable, "--headless", f"-env:UserInstallation={profile}", "--convert-to", "pdf",
             "--outdir", str(temporary), str(source)],
            capture_output=True, text=True, timeout=120,
        )
        generated = temporary / f"{source.stem}.pdf"
        if result.returncode or not generated.is_file():
            raise RuntimeError(f"LibreOffice export failed: {result.stderr or result.stdout}")
        shutil.copy2(generated, output)
    return "LibreOffice"


def render_pdf(path, directory, dpi=144):
    executable = shutil.which("pdftoppm")
    directory = Path(directory).resolve()
    directory.mkdir(parents=True, exist_ok=True)
    if executable:
        subprocess.run([executable, "-r", str(dpi), "-png", str(Path(path).resolve()), str(directory / "page")],
                       check=True, capture_output=True, timeout=120)
        pages = sorted(directory.glob("page-*.png"), key=lambda p: int(p.stem.rsplit("-", 1)[1]))
    else:
        # pdfplumber already uses PDFium for page rasterization.
        import pdfplumber

        pages = []
        with pdfplumber.open(path) as document:
            for number, page in enumerate(document.pages, 1):
                image_path = directory / f"page-{number}.png"
                page.to_image(resolution=dpi).original.convert("RGB").save(image_path)
                pages.append(image_path)
    if not pages:
        raise RuntimeError("PDF rendering produced no page images.")
    return pages
