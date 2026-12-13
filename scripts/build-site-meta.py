#!/usr/bin/env python3
from __future__ import annotations

import json
import re
from pathlib import Path
from xml.sax.saxutils import escape

FRONTMATTER = re.compile(r"^---\n([\s\S]*?)\n---")
SKIP_DIRS = {".git", "node_modules", "dist", "site-kit", ".vitepress"}


def parse_meta(path: Path) -> dict[str, str]:
    text = path.read_text(encoding="utf-8")
    match = FRONTMATTER.match(text)
    if not match:
        return {}
    result = {}
    for line in match.group(1).splitlines():
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        result[key.strip()] = value.strip()
    return result


def build_meta(root: Path, base_url: str, out_dir: str = "_meta") -> Path:
    out = root / out_dir
    out.mkdir(parents=True, exist_ok=True)
    pages = []
    seen = set()
    for path in sorted(root.rglob("*.md")):
        if any(part in SKIP_DIRS for part in path.parts) or out in path.parents:
            continue
        meta = parse_meta(path)
        canonical = meta.get("canonical", "").strip()
        if not canonical:
            continue
        if not canonical.startswith("/"):
            canonical = "/" + canonical
            if not canonical.endswith("/"):
                canonical += "/"
        if canonical in seen:
            continue
        seen.add(canonical)
        updated = meta.get("updated", "1970-01-01")
        title = meta.get("title", path.stem)
        pages.append({"url": canonical, "updated": updated, "title": title})
    sitemap = ["<?xml version=\"1.0\" encoding=\"UTF-8\"?>", "<urlset xmlns=\"http://www.sitemaps.org/schemas/sitemap/0.9\">"]
    for page in pages:
        loc = escape(f"{base_url.rstrip('/')}{page['url']}")
        sitemap.append(f"  <url><loc>{loc}</loc><lastmod>{escape(page['updated'])}</lastmod></url>")
    sitemap.append("</urlset>")
    (out / "sitemap.xml").write_text("\n".join(sitemap) + "\n", encoding="utf-8")
    (out / "search-index.json").write_text(json.dumps(pages, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return out


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("root")
    parser.add_argument("--base-url", required=True)
    args = parser.parse_args()
    result = build_meta(Path(args.root), args.base_url)
    print(f"build-site-meta: wrote {result}")
