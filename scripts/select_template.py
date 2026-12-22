"""Rank the local resume template library using the applicant's actual preferences."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1] / "assets" / "templates"
CATALOG = ROOT / "catalog.json"

ROUTE_GUIDANCE = {
    "builtin": "Use the built-in editable Word renderer in render_resume.py.",
    "docx": "Inspect this DOCX, create a field mapping, and fill a working copy.",
    "pdf-reference": "Adapt the sample PDF to an editable DOCX and compare the resulting design with the original preview.",
    "latex-source": "Render the LaTeX source or construct a corresponding editable Word template from its design before filling.",
    "visual-reference": "Use the local visual preview to reconstruct native, editable Word elements; verify the design before delivery.",
    "component-reference": "Use the selected upstream component and gallery preview as design references to construct an editable Word template.",
}

ROUTE_WEIGHT = {"builtin": 5, "docx": 5, "pdf-reference": 2, "latex-source": 0, "visual-reference": 0, "component-reference": 0}
REFERENCE_ROUTES = {"latex-source", "visual-reference", "component-reference"}


def catalog_path(relative, required=True):
    path = (ROOT / relative).resolve()
    if not path.is_relative_to(ROOT.resolve()):
        raise ValueError(f"Invalid catalog asset: {relative}")
    if not path.is_file():
        if required:
            raise FileNotFoundError(path)
        return None
    return str(path)


def candidate_details(entry, score=None, reasons=None):
    result = dict(entry)
    try:
        result["asset_path"] = catalog_path(entry["asset"])
    except FileNotFoundError as exc:
        raise ValueError(f"Template resource missing: {entry['id']}. Run python scripts/download_templates.py --source {entry['source']}") from exc
    result["preview_path"] = catalog_path(entry["preview"], required=False) if entry.get("preview") else None
    result["workflow"] = ROUTE_GUIDANCE[entry["route"]]
    if score is not None:
        result["score"] = score
        result["reasons"] = reasons
    return result


def score_template(entry, args):
    score = ROUTE_WEIGHT[entry["route"]] + entry.get("priority", 0)
    reasons = []
    purposes = set(args.purpose or ["campus"])
    matched = purposes.intersection(entry["purposes"])
    if matched:
        score += 12 * len(matched)
        reasons.append("purpose: " + ", ".join(sorted(matched)))
    elif "general" in entry["purposes"]:
        score += 2
    specialization = set(entry.get("preferred_purposes", []))
    if specialization:
        if specialization.intersection(purposes):
            score += 5
            reasons.append("specialized for requested purpose")
        else:
            score -= 6

    styles = set(args.style or [])
    style_match = styles.intersection(entry["styles"])
    if style_match:
        score += 9 * len(style_match)
        reasons.append("style: " + ", ".join(sorted(style_match)))
    if args.language:
        if args.language in entry["languages"] or (args.language == "bilingual" and {"zh", "en"}.issubset(entry["languages"])):
            score += 10
            reasons.append("template language: " + args.language)
        elif entry.get("localizable"):
            score += 1
            reasons.append("requires language adaptation")
        else:
            score -= 12
    if args.layout and args.layout != "any":
        if entry["layout"] == args.layout:
            score += 8
            reasons.append("layout: " + args.layout)
        elif entry["layout"] == "unknown":
            score -= 2
        else:
            score -= 8
    if args.capacity:
        if args.capacity in entry["capacity"]:
            score += 5
            reasons.append("content capacity: " + args.capacity)
        else:
            score -= 5
    if args.photo == "no":
        if entry["photo"] == "none":
            score += 7
            reasons.append("no-photo template")
        elif entry["photo"] == "present":
            score -= 8
            reasons.append("sample photo needs a layout adjustment")
    elif args.photo == "yes":
        if entry["photo"] == "present":
            score += 7
            reasons.append("photo area provided")
        elif entry["photo"] == "none":
            score -= 5
    if args.pages == 1 and entry.get("sample_pages", 1) > 1:
        score -= 4
        reasons.append("sample is multi-page; one-page layout needs adaptation")
    if args.pages and args.pages > 1 and entry.get("sample_pages", 1) > 1:
        score += 3
    if entry.get("review_required"):
        score -= 3
        reasons.append("inspect sample graphics and source notices before use")
    return score, reasons


def recommend(catalog, args):
    entries = catalog["templates"]
    if args.id:
        entry = next((entry for entry in entries if entry["id"] == args.id), None)
        if entry is None:
            raise ValueError(f"Unknown template ID: {args.id}")
        return [candidate_details(entry)]

    ranked = []
    for entry in entries:
        if catalog_path(entry["asset"], required=False) is None:
            continue
        if entry["route"] in REFERENCE_ROUTES and not args.include_visual:
            continue
        score, reasons = score_template(entry, args)
        ranked.append((score, entry, reasons))
    ranked.sort(key=lambda item: (-item[0], item[1]["id"]))

    # Explicit layout/photo requirements take precedence when suitable variants exist.
    if args.layout and args.layout != "any":
        exact_layout = [item for item in ranked if item[1]["layout"] == args.layout]
        if exact_layout:
            ranked = exact_layout
    if args.photo != "any":
        preferred = {"none", "optional"} if args.photo == "no" else {"present", "optional"}
        exact_photo = [item for item in ranked if item[1]["photo"] in preferred]
        if exact_photo:
            ranked = exact_photo

    # Offer different source families when their scores remain comparable.
    selected, families, sources = [], set(), set()
    while ranked and len(selected) < args.limit:
        threshold = ranked[0][0] - 10
        comparable = [item for item in ranked if item[0] >= threshold]
        different = next((item for item in comparable if item[1]["source"] not in sources
                          and item[1].get("family", item[1]["id"]) not in families), None)
        fresh = next((item for item in ranked if item[0] >= ranked[0][0] - 20
                      and item[1].get("family", item[1]["id"]) not in families), None)
        chosen = different or fresh or ranked[0]
        ranked.remove(chosen)
        selected.append(chosen)
        sources.add(chosen[1]["source"])
        families.add(chosen[1].get("family", chosen[1]["id"]))
    return [candidate_details(entry, score, reasons) for score, entry, reasons in selected]


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    catalog = json.loads(CATALOG.read_text(encoding="utf-8"))
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--uploaded-template", type=Path, help="User explicitly supplied a layout template; bypass ranking.")
    parser.add_argument("--id", help="Select an explicitly requested catalog template ID.")
    parser.add_argument("--purpose", choices=catalog["purpose_values"], action="append")
    parser.add_argument("--style", choices=catalog["style_values"], action="append")
    parser.add_argument("--language", choices=("zh", "en", "bilingual"))
    parser.add_argument("--layout", choices=("single", "double", "table", "any"))
    parser.add_argument("--capacity", choices=("light", "medium", "high"))
    parser.add_argument("--photo", choices=("yes", "no", "any"), default="any")
    parser.add_argument("--pages", type=int)
    parser.add_argument("--include-visual", action="store_true", help="Include source-only and visual-design references that require reconstruction.")
    parser.add_argument("--limit", type=int, default=3)
    args = parser.parse_args()
    if args.limit < 1 or (args.pages is not None and args.pages < 1):
        parser.error("limit and pages must be positive.")
    if args.uploaded_template:
        path = args.uploaded_template.resolve()
        if not path.is_file() or path.suffix.lower() not in (".docx", ".pdf"):
            parser.error("Uploaded template must be an existing DOCX or PDF.")
        route = "docx" if path.suffix.lower() == ".docx" else "pdf-reference"
        print(json.dumps({"mode": "user-template", "asset_path": str(path), "route": route,
                          "workflow": ROUTE_GUIDANCE[route]}, ensure_ascii=False, indent=2))
        return
    candidates = recommend(catalog, args)
    if not candidates:
        raise ValueError("No candidates in the template catalog.")
    print(json.dumps({"mode": "specified" if args.id else "recommended", "candidates": candidates}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
