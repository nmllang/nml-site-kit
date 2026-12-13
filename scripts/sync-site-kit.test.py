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

if __name__ == "__main__":
    unittest.main()
