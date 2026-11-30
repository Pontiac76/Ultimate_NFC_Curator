#!/usr/bin/env python3
"""Validate that a help.xml expands into renderable display regions/assets.

Usage: scripts/validate-help.py <help.xml> [--content-dir help_content]
Runs the same XML/include expansion used by pi_display.py; does not contact,
restart, or modify a running display service.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from pi_display import xml_help_payload


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("help_xml", type=Path)
    parser.add_argument("--content-dir", type=Path, default=Path("help_content"))
    args = parser.parse_args()
    path = args.help_xml.resolve()
    try:
        payload = xml_help_payload(path)
    except Exception as exc:
        print(f"FAIL: XML could not be parsed: {exc}", file=sys.stderr)
        return 1

    errors: list[str] = []
    pages = payload.get("pages", [])
    if not pages:
        errors.append("no <page> entries found")
    for n, page in enumerate(pages, 1):
        regions = page.get("regions", [])
        if not regions:
            errors.append(f"page {n}: no expanded regions (check include paths/regionsets)")
        for region in regions:
            objects = region.get("objects", [])
            for obj in objects:
                if obj.get("type") not in ("photo", "png", "image", "qr"):
                    continue
                rid = str(obj.get("id", ""))
                resource = next((r for r in payload.get("extern", []) if str(r.get("id", "")) == rid), None)
                if resource and resource.get("save"):
                    asset = args.content_dir.resolve() / "_assets" / Path(str(resource["save"])).name
                elif obj.get("path"):
                    candidate = Path(str(obj["path"]))
                    asset = candidate if candidate.is_absolute() else args.content_dir.resolve() / candidate
                elif obj.get("type") == "qr":
                    asset = args.content_dir.resolve() / "_qr" / f"{rid}.png"
                else:
                    asset = args.content_dir.resolve() / "_assets" / rid
                if not asset.is_file():
                    errors.append(f"page {n}: image/resource {rid!r} missing: {asset}")

    if errors:
        for error in errors:
            print(f"FAIL: {error}", file=sys.stderr)
        return 1
    print(f"OK: {len(pages)} pages expand to renderable regions; local referenced assets exist.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
