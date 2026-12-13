import assert from 'node:assert/strict';
import { mkdtempSync, mkdirSync, writeFileSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';
import test from 'node:test';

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
