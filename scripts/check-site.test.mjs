import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { mkdtempSync, mkdirSync, writeFileSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';
import test from 'node:test';
import { fileURLToPath } from 'node:url';

import { checkSite } from './check-site.mjs';

function fixture(files) {
  const root = mkdtempSync(path.join(tmpdir(), 'check-site-'));
  for (const [rel, body] of Object.entries(files)) {
    const file = path.join(root, rel);
    mkdirSync(path.dirname(file), { recursive: true });
    writeFileSync(file, body, 'utf8');
  }
  return root;
}

function cliPath() {
  return fileURLToPath(new URL('./check-site.mjs', import.meta.url));
}

test('reports missing bilingual mirror when translation is not disabled', () => {
  const root = fixture({ 'content/index.md': '# NML\n' });
  const errors = checkSite(root);
  assert.ok(errors.some(e => e.includes('missing language mirror')));
  rmSync(root, { recursive: true, force: true });
});

test('accepts explicitly untranslated page', () => {
  const root = fixture({
    'content/index.md': '---\ntranslation: false\n---\n# NML\n',
  });
  assert.deepEqual(checkSite(root), []);
  rmSync(root, { recursive: true, force: true });
});

test('reports broken internal link but ignores code blocks and external links', () => {
  const root = fixture({
    'content/index.md': '# NML\n\n[ok](/en/index.md) [bad](./missing.md)\n\n```md\n[ignore](./missing.md)\n```\n',
    'content/en/index.md': '# NML\n',
  });
  const errors = checkSite(root);
  assert.ok(errors.some(e => e.includes('broken link ./missing.md')));
  assert.ok(!errors.some(e => e.includes('ignore')));
  rmSync(root, { recursive: true, force: true });
});

test('reports banned legacy org path outside code', () => {
  const root = fixture({
    'content/index.md': '# NML\n\nSee github.com/nml-lang/spec.\n',
    'content/en/index.md': '# NML\n',
  });
  assert.ok(checkSite(root).some(e => e.includes('banned legacy path')));
  rmSync(root, { recursive: true, force: true });
});

test('CLI prints ok and exits zero for a clean site', () => {
  const root = fixture({
    'content/index.md': '---\ntranslation: false\n---\n# NML\n',
  });
  const result = spawnSync(process.execPath, [cliPath(), root], { encoding: 'utf8' });
  assert.equal(result.status, 0);
  assert.match(result.stdout, /check-site: ok/);
  rmSync(root, { recursive: true, force: true });
});

test('accepts complete bilingual site with absolute /en link', () => {
  const root = fixture({
    'content/index.md': '# NML\n\n[en](/en/index.md)\n',
    'content/en/index.md': '# NML\n',
  });
  assert.deepEqual(checkSite(root), []);
  rmSync(root, { recursive: true, force: true });
});

test('CLI exits non-zero and reports violations', () => {
  const root = fixture({ 'content/index.md': '# NML\n' });
  const result = spawnSync(process.execPath, [cliPath(), root], { encoding: 'utf8' });
  assert.equal(result.status, 1);
  assert.match(result.stderr, /missing language mirror/);
  rmSync(root, { recursive: true, force: true });
});
test('bare and parent paths, missing assets', () => {
  const root = fixture({'docs/index.md':'---\ntranslation: false\n---\n[a](bad.md) [b](../gone.md)', 'assets/manifest.json':'{"assets":[{"id":"x","path":"missing.png"}]}'});
  for (const needle of ['bad.md','gone.md','missing.png']) assert.ok(checkSite(root).some(x=>x.includes(needle)));
});

test('screenshot metadata, attribution and budget', () => {
  const root = fixture({'docs/index.md':'---\ntranslation: false\n---\n', 'assets/a.png':Buffer.alloc(15*1024*1024+1)});
  try {
    const item = {id:'a',type:'screenshot',page:'docs/index.md',path:'assets/a.png',redactions:[{reason:'invalid'}]};
    writeFileSync(path.join(root,'assets/manifest.json'),JSON.stringify({assets:[2,9].map(n=>({...item,markers:Array(n)}))}));
    const errors=checkSite(root);
    assert.equal(errors.filter(e=>e.includes('markers')).length,2);
    for(const word of ['license','caption','duplicate','budget','invalid redaction','missing image or caption']) assert.ok(errors.some(e=>e.includes(word)),word);
  } finally { rmSync(root,{recursive:true,force:true}); }
});
