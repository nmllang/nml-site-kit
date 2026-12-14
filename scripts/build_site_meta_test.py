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
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.base = 'https://nml-lang.org'
        self.text = "---\nid: home\ntitle: NML\nstatus: draft\nnml_version: '0.5'\nupdated: 2026-12-13\ncanonical: /\n---\n# NML\n"
        write(self.root,'content/index.md',self.text)

    def test_index(self):
        write(self.root,'docs/index.md','invalid dev')
        out = build_meta(self.root,self.base)
        self.assertEqual(json.loads((out/'search-index.json').read_text())[0]['url'],self.base+'/')
        self.assertIn('2026-12-13',(out/'sitemap.xml').read_text())

    def test_missing_date(self):
        write(self.root,'content/index.md',self.text.replace('updated:', 'other:'))
        with self.assertRaises(ValueError): build_meta(self.root,self.base)

    def test_wrong_route(self):
        for url in ['/index/', 'https://invalid.example/', '/?q=x', 'relative']:
            write(self.root,'content/index.md',self.text.replace('canonical: /','canonical: '+url))
            with self.assertRaises(ValueError): build_meta(self.root,self.base)

    def test_duplicate(self):
        for name in ['a.md','a/index.md']:
            write(self.root,'content/'+name,self.text.replace('canonical: /','canonical: /a/'))
        with self.assertRaises(ValueError): build_meta(self.root,self.base)

    def test_bad_output(self):
        import runpy
        check = runpy.run_path(str(Path(__file__).with_name('check-output.py')))['check']
        out = build_meta(self.root,self.base)
        with self.assertRaises(FileNotFoundError):
            check(self.root,out,'content',self.base)
        for target in ['wrong', self.base+'/']:
            write(out,'index.html',f'<link rel="canonical" href="{target}"><a href="#absent">link</a>')
            with self.assertRaisesRegex(ValueError,'expected' if target=='wrong' else 'bad fragment'):
                check(self.root,out,'content',self.base)

    def test_crlf(self):
        (self.root/'content/index.md').write_bytes(self.text.replace('\n','\r\n').encode())
        out = build_meta(self.root,self.base)
        self.assertEqual(ElementTree.parse(out/'sitemap.xml').findtext('.//{*}loc'),self.base+'/')
