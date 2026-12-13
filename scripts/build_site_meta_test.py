import json
import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree

from build_site_meta import build_meta


def write(root: Path, rel: str, text: str) -> None:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


class BuildMetaTest(unittest.TestCase):
    def test_generates_sitemap_and_search_index(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root, "content/index.md", "---\ncanonical: /\nupdated: 2026-12-13\ntitle: NML\n---\n# NML\n")
            out = build_meta(root, base_url="https://nml-lang.org")
            sitemap = (out / "sitemap.xml").read_text(encoding="utf-8")
            search = (out / "search-index.json").read_text(encoding="utf-8")
            self.assertIn("https://nml-lang.org/", sitemap)
            self.assertIn("2026-12-13", sitemap)
            self.assertIn('"url": "/"', search)

    def test_skips_empty_canonical_and_ignored_dirs(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root, "content/empty.md", "---\ncanonical:\n---\n# empty\n")
            write(root, "site-kit/skip.md", "---\ncanonical: /skip/\n---\n# skip\n")
            write(root, ".vitepress/skip.md", "---\ncanonical: /vt/\n---\n# vt\n")
            write(root, "docs/keep.md", "---\ncanonical: relative\nupdated: 2026-01-01\n---\n# keep\n")
            out = build_meta(root, base_url="https://nml-lang.org")
            search = json.loads((out / "search-index.json").read_text(encoding="utf-8"))
            self.assertEqual([page["url"] for page in search], ["/relative/"])

    def test_escapes_xml_and_parses(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root, "content/index.md", "---\ncanonical: /a?x=1&y=2\nupdated: 2026-12-13\n---\n# NML\n")
            out = build_meta(root, base_url="https://nml-lang.org")
            tree = ElementTree.parse(out / "sitemap.xml")
            locs = [node.text for node in tree.iter() if node.tag.endswith("loc")]
            self.assertEqual(locs, ["https://nml-lang.org/a?x=1&y=2"])

    def test_deduplicates_canonical(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root, "content/a.md", "---\ncanonical: /dup/\n---\n# a\n")
            write(root, "content/b.md", "---\ncanonical: /dup/\n---\n# b\n")
            out = build_meta(root, base_url="https://nml-lang.org")
            tree = ElementTree.parse(out / "sitemap.xml")
            locs = [node.text for node in tree.iter() if node.tag.endswith("loc")]
            self.assertEqual(locs, ["https://nml-lang.org/dup/"])

    def test_crlf_frontmatter(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root, "content/index.md", "---\r\ncanonical: /crlf/\r\nupdated: 2026-02-02\r\n---\r\n# NML\r\n")
            out = build_meta(root, base_url="https://nml-lang.org")
            search = json.loads((out / "search-index.json").read_text(encoding="utf-8"))
            self.assertEqual(search[0]["url"], "/crlf/")


if __name__ == "__main__":
    unittest.main()
