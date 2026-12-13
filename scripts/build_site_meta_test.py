import tempfile
import unittest
from pathlib import Path

from build_site_meta import build_meta


class BuildMetaTest(unittest.TestCase):
    def test_generates_sitemap_and_search_index(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "content").mkdir()
            (root / "content" / "index.md").write_text(
                "---\ncanonical: /\nupdated: 2026-12-13\n---\n# NML\n", encoding="utf-8"
            )
            out = build_meta(root, base_url="https://nml-lang.org")
            sitemap = (out / "sitemap.xml").read_text(encoding="utf-8")
            search = (out / "search-index.json").read_text(encoding="utf-8")
            self.assertIn("https://nml-lang.org/", sitemap)
            self.assertIn("2026-12-13", sitemap)
            self.assertIn('"url": "/"', search)


if __name__ == "__main__":
    unittest.main()
