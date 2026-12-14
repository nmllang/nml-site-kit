import argparse
import json
import re
import subprocess
from datetime import date
from pathlib import Path
from xml.etree import ElementTree as ET

import yaml
from jsonschema import Draft202012Validator, FormatChecker
from site_routes import route

SCHEMA = Path(__file__).resolve().parents[1] / 'schemas/page.schema.json'
VALIDATOR = Draft202012Validator(json.loads(SCHEMA.read_text()), format_checker=FormatChecker())


def parse_meta(path):
    text = path.read_text('utf8')
    if not text.startswith('---\n'):
        raise ValueError(f'{path}: missing frontmatter')
    meta = yaml.safe_load(text.split('---', 2)[1])
    if isinstance(meta.get('updated'), date):
        meta['updated'] = meta['updated'].isoformat()
    return meta


def pages(root, source):
    seen = set()
    for path in sorted((root / source).rglob('*.md')):
        rel = path.relative_to(root).as_posix()
        expected = route(rel)
        meta = parse_meta(path)
        errors = list(VALIDATOR.iter_errors(meta))
        if errors:
            raise ValueError(f'{rel}: {errors[0].message}')
        if 'changes' not in path.parts and re.search(r'(?:^|-)v\d+\.|-draft$', path.stem):
            raise ValueError(f'{rel}: versioned filename')
        if meta['canonical'] != expected or expected in seen:
            raise ValueError(f'{rel}: wrong or duplicate canonical, expected {expected}')
        seen.add(expected)
        yield path, meta
    if not seen:
        raise ValueError(f'No pages under {source}')


def build_meta(root, base_url, out_dir='_meta', source='content'):
    out = root / out_dir
    out.mkdir(parents=True, exist_ok=True)
    index = []
    site = ET.Element('urlset', xmlns='http://www.sitemaps.org/schemas/sitemap/0.9')
    for path, meta in pages(root, source):
        url = base_url.rstrip('/') + meta['canonical']
        git = subprocess.run(['git','log','-1','--format=%cs','--',str(path.resolve())], cwd=root,
                             capture_output=True, text=True)
        updated = git.stdout.strip() or meta['updated']
        body = path.read_text('utf8').split('---', 2)[2].strip()
        index.append(dict(url=url, updated=updated, title=meta['title'],
                          lang='en' if meta['canonical'].startswith('/en/') else 'zh',
                          headings=re.findall(r'^##+ (.+)$',body,re.M), text=body))
        item = ET.SubElement(site,'url')
        ET.SubElement(item,'loc').text = url
        ET.SubElement(item,'lastmod').text = updated
    ET.ElementTree(site).write(out/'sitemap.xml',encoding='utf-8',xml_declaration=True)
    (out/'search-index.json').write_text(json.dumps(index,ensure_ascii=False,indent=2)+'\n','utf8')
    (out/'robots.txt').write_text(f'User-agent: *\nAllow: /\nSitemap: {base_url.rstrip("/")}/sitemap.xml\n','utf8')
    return out


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('root', type=Path)
    parser.add_argument('--base-url', required=True)
    parser.add_argument('--source')
    parser.add_argument('--out', default='_meta')
    args = parser.parse_args()
    source = args.source or ('content' if (args.root/'content').exists() else 'versions/v0.5')
    print(build_meta(args.root, args.base_url, args.out, source))
