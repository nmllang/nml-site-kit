import tempfile
import unittest
from pathlib import Path

from sync_site_kit import sync

class SyncSiteKitTest(unittest.TestCase):
    def test_copies_real_files_and_records_sha(self):
        with tempfile.TemporaryDirectory() as src, tempfile.TemporaryDirectory() as dst:
            source = Path(src)
            (source / "README.md").write_text("kit", encoding="utf-8")
            (source / "scripts").mkdir()
            (source / "scripts" / "check-site.mjs").write_text("ok", encoding="utf-8")
            target = Path(dst) / "site-kit"
            sync(source, target, git_sha="abc1234")
            self.assertTrue((target / "README.md").is_file())
            self.assertTrue((target / "scripts" / "check-site.mjs").is_file())
            self.assertEqual((target / "SOURCE_SHA").read_text(encoding="utf-8"), "abc1234\n")

    def test_ignores_generated_and_vcs_paths(self):
        with tempfile.TemporaryDirectory() as src, tempfile.TemporaryDirectory() as dst:
            source = Path(src)
            (source / "README.md").write_text("kit", encoding="utf-8")
            (source / ".git").mkdir()
            (source / ".git" / "config").write_text("git", encoding="utf-8")
            (source / "node_modules").mkdir()
            (source / "node_modules" / "x.js").write_text("js", encoding="utf-8")
            (source / "__pycache__").mkdir()
            (source / "__pycache__" / "x.pyc").write_text("pyc", encoding="utf-8")
            (source / "junk.pyc").write_text("pyc", encoding="utf-8")
            target = Path(dst) / "site-kit"
            sync(source, target, git_sha="abc1234")
            self.assertTrue((target / "README.md").is_file())
            self.assertFalse((target / ".git" / "config").exists())
            self.assertFalse((target / "node_modules" / "x.js").exists())
            self.assertFalse((target / "__pycache__" / "x.pyc").exists())
            self.assertFalse((target / "junk.pyc").exists())

    def test_overwrites_existing_target(self):
        with tempfile.TemporaryDirectory() as src, tempfile.TemporaryDirectory() as dst:
            source = Path(src)
            (source / "README.md").write_text("kit", encoding="utf-8")
            (source / "new.txt").write_text("new", encoding="utf-8")
            target = Path(dst) / "site-kit"
            target.mkdir()
            (target / "stale.txt").write_text("stale", encoding="utf-8")
            sync(source, target, git_sha="abc1234")
            self.assertFalse((target / "stale.txt").exists())
            self.assertTrue((target / "new.txt").is_file())
            self.assertTrue((target / "README.md").is_file())

    def test_rejects_source_without_readme(self):
        with tempfile.TemporaryDirectory() as src, tempfile.TemporaryDirectory() as dst:
            source = Path(src)
            target = Path(dst) / "site-kit"
            with self.assertRaises(ValueError):
                sync(source, target)

if __name__ == "__main__":
    unittest.main()
