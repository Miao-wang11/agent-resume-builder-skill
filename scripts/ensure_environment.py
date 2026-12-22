"""Find a usable Python, provision missing dependencies and verify document rendering."""

from __future__ import annotations

import argparse
import importlib
import importlib.metadata
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


HERE = Path(__file__).resolve().parent
REQUIREMENTS = HERE / "requirements.txt"
MIN_PYTHON = (3, 11)
MODULES = {"python-docx": "docx", "pdfplumber": "pdfplumber", "Pillow": "PIL.Image"}


def run(command, timeout=180):
    return subprocess.run(command, capture_output=True, text=True, encoding="utf-8",
                          errors="replace", timeout=timeout)


def version_numbers(value):
    match = re.match(r"\d+(?:\.\d+)*", value)
    if not match:
        raise ValueError(f"Unknown package version: {value}")
    numbers = tuple(int(part) for part in match.group().split("."))
    return numbers + (0,) * (3 - len(numbers))


def dependency_probe():
    report = {"python": sys.executable, "version": sys.version.split()[0],
              "supported": sys.version_info[:2] >= MIN_PYTHON, "missing": [], "packages": {}}
    if not report["supported"]:
        return report
    for requirement in REQUIREMENTS.read_text(encoding="utf-8").splitlines():
        if not requirement.strip():
            continue
        name, minimum = requirement.strip().split(">=", 1)
        try:
            installed = importlib.metadata.version(name)
            if version_numbers(installed) < version_numbers(minimum):
                raise ImportError(f"installed version {installed} is below {minimum}")
            importlib.import_module(MODULES[name])
            report["packages"][name] = installed
        except (ImportError, OSError, ValueError) as exc:
            report["missing"].append(f"{requirement}: {exc}")
    # PDFium is installed by pdfplumber and is the fallback when Poppler is absent.
    try:
        importlib.import_module("pypdfium2")
    except (ImportError, OSError) as exc:
        report["missing"].append(f"pypdfium2: {exc}")
    return report


def rendering_probe(engine):
    import pdfplumber
    from docx import Document
    from PIL import Image

    from common import render_pdf, word_backend

    with tempfile.TemporaryDirectory(prefix="resume-environment-") as temporary:
        directory = Path(temporary)
        docx, pdf = directory / "probe.docx", directory / "probe.pdf"
        document = Document()
        document.add_paragraph("Resume environment check")
        document.save(docx)
        renderer = word_backend("docx-to-pdf", docx, pdf, engine)
        with pdfplumber.open(pdf) as result:
            if len(result.pages) != 1 or "Resume environment check" not in (result.pages[0].extract_text() or ""):
                raise RuntimeError("The document renderer did not produce the expected editable text in PDF.")
        pages = render_pdf(pdf, directory / "pages", dpi=96)
        if len(pages) != 1:
            raise RuntimeError("The PDF rasterizer did not produce the expected page.")
        with Image.open(pages[0]) as image:
            image.verify()
    return {"engine": "word" if renderer == "Microsoft Word" else "libreoffice",
            "renderer": renderer, "pdf_renderer": "Poppler" if shutil.which("pdftoppm") else "PDFium"}


def venv_python(directory):
    if os.name == "nt":
        # MSYS-based Python distributions create a Unix-style bin directory on Windows.
        for relative in ("Scripts/python.exe", "bin/python.exe"):
            candidate = directory / relative
            if candidate.is_file():
                return candidate
        return directory / "Scripts/python.exe"
    return directory / "bin/python"


def candidate_commands(directory):
    candidates = [[sys.executable]]
    if venv_python(directory).is_file():
        candidates.append([str(venv_python(directory))])
    for name in ("python3", "python", "py"):
        executable = shutil.which(name)
        if executable:
            candidates.append([executable, "-3"] if name == "py" else [executable])
    return list(dict.fromkeys(tuple(command) for command in candidates))


def probe(command):
    try:
        result = run([*command, str(Path(__file__).resolve()), "--probe-dependencies"], timeout=30)
        if result.returncode == 0:
            return json.loads(result.stdout)
    except (OSError, subprocess.TimeoutExpired, ValueError):
        pass
    return None


def provision(directory, base):
    if directory.exists() and not (directory / "pyvenv.cfg").is_file():
        raise RuntimeError(f"Environment path is already in use: {directory}. Choose a different --venv-dir.")
    if not venv_python(directory).is_file():
        created = run([base, "-m", "venv", str(directory)], timeout=180)
        if created.returncode != 0:
            raise RuntimeError(f"Could not create a virtual environment: {(created.stderr or created.stdout).strip()}")
    python = str(venv_python(directory))
    if run([python, "-m", "pip", "--version"], timeout=30).returncode != 0:
        seeded = run([python, "-m", "ensurepip", "--upgrade"], timeout=180)
        if seeded.returncode != 0:
            raise RuntimeError(f"Could not prepare pip in the virtual environment: {(seeded.stderr or seeded.stdout).strip()}")
    installed = run([python, "-m", "pip", "--disable-pip-version-check", "install", "-r", str(REQUIREMENTS)], timeout=300)
    if installed.returncode != 0:
        raise RuntimeError(f"Could not install the resume dependencies: {(installed.stderr or installed.stdout).strip()}")
    checked = probe([python])
    if not checked or not checked["supported"] or checked["missing"]:
        raise RuntimeError(f"The isolated Python environment did not pass dependency verification: {checked}")
    return checked


def ensure(args):
    directory = args.venv_dir.resolve()
    available = []
    for command in candidate_commands(directory):
        checked = probe(command)
        if checked and checked["supported"]:
            if not checked["missing"]:
                return finish(checked, args, "existing")
            available.append(checked)
    if not available:
        return {"status": "python_missing", "error": "Python 3.11 or newer was not found."}
    if args.check_only:
        return {"status": "dependencies_missing", **available[0]}
    try:
        checked = provision(directory, available[0]["python"])
    except (OSError, RuntimeError, subprocess.TimeoutExpired) as exc:
        return {"status": "dependency_setup_failed", "python": available[0]["python"], "error": str(exc)}
    return finish(checked, args, "installed")


def finish(checked, args, source):
    report = {"status": "ready", "python": checked["python"], "python_version": checked["version"],
              "packages": checked["packages"], "dependency_source": source}
    if args.python_only:
        return report
    try:
        result = run([checked["python"], str(Path(__file__).resolve()), "--probe-renderer", args.engine], timeout=300)
        if result.returncode != 0:
            raise RuntimeError((result.stderr or result.stdout).strip())
        report.update(json.loads(result.stdout))
    except (OSError, ValueError, RuntimeError, subprocess.TimeoutExpired) as exc:
        report.update(status="renderer_unavailable", error=str(exc))
    return report


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--venv-dir", type=Path, default=Path.cwd() / ".resume-builder-env",
                        help="Location for an isolated environment when dependencies are missing.")
    parser.add_argument("--check-only", action="store_true", help="Detect and verify without installing dependencies.")
    parser.add_argument("--python-only", action="store_true", help="Prepare Python libraries without testing Word/PDF export.")
    parser.add_argument("--engine", choices=("auto", "word", "libreoffice"), default="auto")
    parser.add_argument("--probe-dependencies", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--probe-renderer", choices=("auto", "word", "libreoffice"), help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.probe_dependencies:
        report = dependency_probe()
    elif args.probe_renderer:
        try:
            report = rendering_probe(args.probe_renderer)
        except Exception as exc:
            print(str(exc), file=sys.stderr)
            return 1
    else:
        report = ensure(args)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report.get("status", "ready") == "ready" else 1


if __name__ == "__main__":
    sys.exit(main())
