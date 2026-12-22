"""Restore pinned third-party template resources and verify their Git blob hashes."""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import hashlib
import json
from pathlib import Path
import re
import shutil
import sys
import tempfile
import time
from urllib.parse import quote
from urllib.request import Request, urlopen


ROOT = Path(__file__).resolve().parents[1] / "assets" / "templates"
MANIFEST = ROOT / "sources.json"


def read_manifest():
    return json.loads(MANIFEST.read_text(encoding="utf-8"))["sources"]


def matches(data, item):
    blob = b"blob " + str(len(data)).encode("ascii") + b"\0" + data
    return len(data) == item["size"] and hashlib.sha1(blob).hexdigest() == item["git_blob_sha"]


def target_path(source, item):
    folder = (ROOT / source["folder"]).resolve()
    target = (folder / item["path"]).resolve()
    if folder.parent != ROOT.resolve() or not target.is_relative_to(folder) or target == folder:
        raise ValueError(f"Unsafe template destination: {item['path']}")
    return target


def download_file(source, item, verify_only=False):
    target = target_path(source, item)
    if target.is_file():
        if matches(target.read_bytes(), item):
            return "verified"
        raise ValueError(f"Local file differs from the pinned source: {target}. Preserve or relocate your modified copy first.")
    if verify_only:
        raise FileNotFoundError(target)

    repo, commit = source["repo"], source["commit"]
    if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repo) or not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise ValueError(f"Invalid source repository or commit: {repo}")
    url = f"https://raw.githubusercontent.com/{repo}/{commit}/{quote(item['path'], safe='/')}"
    request = Request(url, headers={"User-Agent": "agent-resume-builder-skill/template-downloader"})
    for attempt in range(3):
        try:
            with urlopen(request, timeout=45) as response:
                data = response.read(item["size"] + 1)
            if not matches(data, item):
                raise ValueError("Downloaded file does not match the pinned size and Git blob hash.")
            break
        except (OSError, ValueError) as exc:
            if attempt == 2:
                raise RuntimeError(f"Could not retrieve {repo}/{item['path']}: {exc}") from exc
            time.sleep(attempt + 1)

    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=target.parent, suffix=".download", delete=False) as stream:
        temporary = Path(stream.name)
        stream.write(data)
    try:
        if target.exists():
            if not matches(target.read_bytes(), item):
                raise ValueError(f"Destination changed during download: {target}")
        else:
            temporary.replace(target)
    finally:
        if temporary.exists():
            temporary.unlink()
    return "downloaded"


def render_missing_previews(selected):
    from common import render_pdf, word_backend

    catalog = json.loads((ROOT / "catalog.json").read_text(encoding="utf-8"))["templates"]
    for entry in catalog:
        if entry["source"] not in selected or entry["route"] != "docx" or not entry.get("preview"):
            continue
        asset = (ROOT / entry["asset"]).resolve()
        preview = (ROOT / entry["preview"]).resolve()
        if not asset.is_relative_to(ROOT.resolve()) or not preview.is_relative_to(ROOT.resolve()):
            raise ValueError(f"Unsafe catalog path: {entry['id']}")
        if preview.exists() or not asset.is_file() or preview.suffix.lower() != ".png":
            continue
        with tempfile.TemporaryDirectory(prefix="resume-template-preview-") as work:
            work = Path(work)
            try:
                pdf = work / "preview.pdf"
                word_backend("docx-to-pdf", asset, pdf)
                pages = render_pdf(pdf, work / "pages", dpi=120)
                preview.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(pages[0], preview)
                print(f"Preview generated: {entry['id']}")
            except (OSError, RuntimeError) as exc:
                print(f"Preview can be generated when selected ({entry['id']}): {exc}", file=sys.stderr)


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sources = read_manifest()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", action="append", choices=[source["folder"] for source in sources],
                        help="Restore a specific source (repeat for multiple sources).")
    parser.add_argument("--list", action="store_true", help="List registered upstream sources.")
    parser.add_argument("--verify-only", action="store_true", help="Verify local source files without network requests.")
    parser.add_argument("--render-previews", action="store_true", help="Generate missing Word previews using an available renderer.")
    args = parser.parse_args()
    selected = [source for source in sources if not args.source or source["folder"] in args.source]
    if args.list:
        for source in selected:
            print(f"{source['folder']}: {source['repo']} ({len(source['files'])} files; {source['license']})")
        return

    jobs = [(source, item) for source in selected for item in source["files"]]
    counts = {"verified": 0, "downloaded": 0}
    errors = []
    with ThreadPoolExecutor(max_workers=6) as pool:
        futures = [pool.submit(download_file, source, item, args.verify_only) for source, item in jobs]
        for future in as_completed(futures):
            try:
                counts[future.result()] += 1
            except (OSError, RuntimeError, ValueError) as exc:
                errors.append(str(exc))
    print(f"Verified existing: {counts['verified']}; downloaded: {counts['downloaded']}; failed: {len(errors)}")
    if errors:
        print("\n".join(errors), file=sys.stderr)
        raise SystemExit(1)
    if args.render_previews:
        render_missing_previews({source["folder"] for source in selected})


if __name__ == "__main__":
    main()
