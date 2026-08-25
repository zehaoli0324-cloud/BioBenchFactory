#!/usr/bin/env python3
"""Repository/accession inventory and optional URL reachability checker."""
from __future__ import annotations
import argparse, json, urllib.request, urllib.error
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from scripts import research_map  # noqa: E402


def check(url: str, timeout: int = 10) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": "biological-ai4s-benchmark-skill/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return {"reachable": True, "status": getattr(r, "status", 200), "final_url": r.geturl()}
    except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError) as e:
        return {"reachable": False, "error": str(e)}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--text", nargs="+", required=True)
    ap.add_argument("--check-urls", action="store_true")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    _, texts = research_map.load_sources(args.text)
    data, code, state = research_map.extract_assets(texts)
    if args.check_urls:
        for a in data:
            if a.get("canonical_url"):
                a["http_check"] = check(a["canonical_url"])
                a["accessibility"] = "REACHABLE" if a["http_check"].get("reachable") else "UNREACHABLE_OR_BLOCKED"
        for a in code:
            a["http_check"] = check(a["url"])
            a["accessibility"] = "REACHABLE" if a["http_check"].get("reachable") else "UNREACHABLE_OR_BLOCKED"
    Path(args.out).write_text(json.dumps({"data_assets": data, "code_assets": code, "search_state": state}, indent=2, ensure_ascii=False), encoding="utf-8")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
