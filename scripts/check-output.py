"""Check local references and canonical sets against the staged output."""
import argparse
import json
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlsplit, unquote
from xml.etree import ElementTree
from build_site_meta import pages


class Page(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.ids, self.links, self.canonical = set(), [], []
        self.feed(path.read_text('utf8'))

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if 'id' in a:
            self.ids.add(a['id'])
        if a.get('rel') == 'canonical':
            self.canonical.append(a['href'])
        for key in ('href','src'):
            if a.get(key):
                self.links.append(a[key])


def check(root, out, source, base, metadata=True):
    expected = set()
    parsed = {}
    for _, meta in pages(root,source):
        url = base + meta['canonical']
        expected.add(url)
        file = out / meta['canonical'].strip('/') / 'index.html'
        page = parsed[file] = Page(file)
        if page.canonical != [url]:
            raise ValueError(f'{file}: expected {url}, got {page.canonical}')
    for file, page in parsed.items():
        url = base + '/' + file.relative_to(out).as_posix().removesuffix('index.html')
        for link in page.links:
            target = urlsplit(urljoin(url,link))
            if target.netloc != urlsplit(base).netloc:
                continue
            dest = out / unquote(target.path).lstrip('/')
            if dest.is_dir():
                dest = dest/'index.html'
            if not dest.is_file():
                raise ValueError(f'{file}: missing {link}')
            if target.fragment and dest in parsed and unquote(target.fragment) not in parsed[dest].ids:
                raise ValueError(f'{file}: bad fragment {link}')
    if metadata:
        sitemap = ElementTree.parse(out/'sitemap.xml')
        for urls in ([el.text for el in sitemap.findall('.//{*}loc')],
                     [p['url'] for p in json.loads((out/'search-index.json').read_text('utf8'))]):
            if len(urls) != len(expected) or set(urls) != expected:
                raise ValueError(f'Index differs from pages: {set(urls) ^ expected}')
    print(f'Validated {len(parsed)} pages under {source}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('out', type=Path)
    parser.add_argument('source')
    parser.add_argument('base')
    parser.add_argument('--preview', action='store_true')
    args = parser.parse_args()
    check(Path.cwd(),args.out.resolve(),args.source,args.base,not args.preview)
