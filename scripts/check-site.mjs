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
  let total = 0;
  for (const item of entries) {
    if (!item || typeof item !== 'object') {
      errors.push('assets/manifest.json: invalid entry');
      continue;
    }
    if (!/^[a-z0-9][a-z0-9/-]*$/.test(item.id || '')) errors.push(`bad asset id ${item.id}`);
    const rel = item.page || '';
    if (rel && !existsSync(path.join(root, rel))) errors.push(`${item.id}: missing page ${rel}`);
    const image = path.join(root, item.path || '');
    if (item.path && existsSync(image)) total += statSync(image).size;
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
    for (const m of body.matchAll(/\]\(\s*(\/|\.\/)([^)\s"']*)/g)) {
      const link = `${m[1]}${m[2]}`;
      if (!targetExists(link, page, rootAbs)) {
        errors.push(`${rel}: broken link ${link}`);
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
