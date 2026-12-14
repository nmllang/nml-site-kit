#!/usr/bin/env node
import { existsSync, readdirSync, readFileSync, statSync } from 'node:fs';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

const IGNORE_DIRS = new Set(['.git', 'node_modules', 'dist', 'site-kit', '.vitepress']);
const PAGE_DIRS = ['content', 'docs', 'versions'];
const LEGACY = /github\.com\/nml-lang\/|FEPG_ROOT|[A-Za-z]:\\/;
const REDACTION_REASONS = new Set([
  'username', 'email', 'avatar', 'home-path', 'member-name',
  'member-email', 'org-name', 'invite-token', 'api-endpoint',
]);

function toPosix(value) {
  return value.split(path.sep).join('/');
}

function walk(dir, acc = []) {
  if (!existsSync(dir)) return acc;
  for (const entry of readdirSync(dir, { withFileTypes: true })) {
    if (IGNORE_DIRS.has(entry.name)) continue;
    const full = path.join(dir, entry.name);
    if (entry.isDirectory()) walk(full, acc);
    else if (entry.name.endsWith('.md')) acc.push(full);
  }
  return acc;
}

function stripCode(text) {
  const kept = [];
  let fence = null;
  for (const line of text.split(/\r?\n/)) {
    const match = line.match(/^\s*(`{3,}|~{3,})/);
    if (fence) {
      if (match && match[1][0] === fence[0] && match[1].length >= fence.length) fence = null;
      continue;
    }
    if (match) {
      fence = match[1];
      continue;
    }
    kept.push(line);
  }
  return kept.join('\n').replace(/`[^`\n]*`/g, '');
}

function frontmatter(text) {
  const match = text.match(/^---\n([\s\S]*?)\n---/);
  if (!match) return {};
  return Object.fromEntries(
    match[1].split(/\r?\n/).filter(Boolean).map(line => {
      const [key, ...rest] = line.split(':');
      return [key.trim(), rest.join(':').trim()];
    })
  );
}

function existsCandidate(abs) {
  return existsSync(abs) || existsSync(`${abs}.md`) || existsSync(path.join(abs, 'index.md'));
}

function mirrorPath(root, rel) {
  const parts = rel.split('/');
  const top = parts[0];
  const rest = parts.slice(1);
  const mirrorRel = rest[0] === 'en'
    ? [top, ...rest.slice(1)].join('/')
    : [top, 'en', ...rest].join('/');
  return path.join(root, mirrorRel);
}

function targetExists(link, page, root) {
  const clean = link.split('#')[0].split('?')[0];
  if (!clean || /^(https?:|mailto:)/.test(clean) || clean.startsWith('//')) return true;
  if (clean.startsWith('/')) {
    const rel = clean.replace(/^\/+/, '');
    return PAGE_DIRS.some(dir => existsCandidate(path.join(root, dir, rel)));
  }
  return existsCandidate(path.resolve(path.dirname(page), clean));
}

function checkManifest(root, errors) {
  const manifest = path.join(root, 'assets', 'manifest.json');
  if (!existsSync(manifest)) return;
  let data;
  try {
    data = JSON.parse(readFileSync(manifest, 'utf8'));
  } catch {
    errors.push('assets/manifest.json: invalid JSON');
    return;
  }
  const entries = Array.isArray(data?.assets) ? data.assets : [];
  if (!Array.isArray(data?.assets)) errors.push('assets/manifest.json: expected assets array');
  const ids = new Set();
  let total = 0;
  for (const item of entries) {
    if (!item || typeof item !== 'object') {
      errors.push('assets/manifest.json: invalid entry');
      continue;
    }
    if (!/^[a-z0-9][a-z0-9/-]*$/.test(item.id || '')) errors.push(`bad asset id ${item.id}`);
    if (ids.has(item.id)) errors.push(`duplicate asset ${item.id}`);
    ids.add(item.id);
    for (const key of ['page','path','alt','caption','source','license']) {
      if (!item[key]?.trim?.()) errors.push(`${item.id}: missing ${key}`);
    }
    if (!Array.isArray(item.redactions)) errors.push(`${item.id}: missing redactions`);
    if (item.type === 'screenshot' && (!Array.isArray(item.markers) || item.markers.length < 3 || item.markers.length > 8)) errors.push(`${item.id}: expected 3–8 markers`);
    const rel = item.page || '';
    if (rel && !existsSync(path.join(root, rel))) errors.push(`${item.id}: missing page ${rel}`);
    const image = path.join(root, item.path || '');
    if (!item.path || !existsSync(image) || !statSync(image).isFile()) errors.push(`missing image ${item.path}`);
    else total += statSync(image).size;
    if (rel && existsSync(path.join(root,rel)) && statSync(path.join(root,rel)).isFile()) {
      const page = path.join(root,rel);
      const body = stripCode(readFileSync(page,'utf8'));
      const embedded = [...body.matchAll(/!\[([^\]]*)\]\(([^)\s]+)/g)].some(([,alt,src]) =>
        alt === item.alt && path.resolve(src.startsWith('/') ? root : path.dirname(page), src.replace(/^\//,'')) === image);
      if (!embedded || !body.includes(item.caption)) errors.push(`${rel}: missing image or caption for ${item.id}`);
    }
    for (const redaction of Array.isArray(item.redactions) ? item.redactions : []) {
      if (!redaction || !REDACTION_REASONS.has(redaction.reason)) {
        errors.push(`${item.id}: invalid redaction reason ${redaction?.reason}`);
      }
    }
  }
  if (total > 15 * 1024 * 1024) errors.push(`image budget exceeded: ${total} bytes`);
}

export function checkSite(root) {
  const errors = [];
  const rootAbs = path.resolve(root);
  const pages = PAGE_DIRS.flatMap(dir => walk(path.join(rootAbs, dir)));
  for (const page of pages) {
    const text = readFileSync(page, 'utf8').replace(/\r\n/g, '\n');
    const meta = frontmatter(text);
    const rel = toPosix(path.relative(rootAbs, page));
    if (meta.translation !== 'false') {
      if (!existsCandidate(mirrorPath(rootAbs, rel))) errors.push(`${rel}: missing language mirror`);
    }
    const body = stripCode(text);
    for (const m of body.matchAll(/(?:\]\(\s*|^\s*\[[^\]]+\]:\s*)([^)\s"']+)/gm)) {
      const link = m[1];
      if (!targetExists(link, page, rootAbs)) {
        errors.push(`${rel}:${body.slice(0,m.index).split('\n').length}: broken link ${link}`);
      }
    }
    if (LEGACY.test(body) && meta.allowLegacy !== 'true') {
      errors.push(`${rel}: banned legacy path`);
    }
  }
  checkManifest(rootAbs, errors);
  return errors;
}

if (process.argv[1] && pathToFileURL(path.resolve(process.argv[1])).href === import.meta.url) {
  const errors = checkSite(process.argv[2] || process.cwd());
  if (errors.length) {
    console.error(errors.join('\n'));
    process.exit(1);
  }
  console.log('check-site: ok');
}
