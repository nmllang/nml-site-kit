# nml-site-kit

[简体中文](README.zh-CN.md) | English

Shared site toolkit consumed by `nml-spec/` and `nmllang.github.io/` (and other projects) via **copying**, not symlinks or junctions. The toolkit is its own Git repository.

## Consuming the toolkit

From the root of a consumer repository, run:

```bash
python ../nml-site-kit/scripts/sync-site-kit.py
```

The script copies the toolkit into `site-kit/` under the directory where it is run, overwriting any existing target directory, ignoring `.git`, `__pycache__`, `*.pyc`, and `node_modules`, and writes `SOURCE_SHA` in the target with the toolkit's full commit SHA (`unknown` if unavailable).

It can also be called from Python:

```python
from sync_site_kit import sync

sync(Path("../nml-site-kit"), Path("site-kit"))
```

## Module overview

- `scripts/sync-site-kit.py`: sync entry point; provides `sync()`, `source_sha()`, and the `main()` CLI, copying the toolkit into a consumer.
- `scripts/sync_site_kit.py`: Python import compatibility shim. Because hyphens cannot appear in module names, tests and Python callers import `sync_site_kit` and forward to the script above.
- `scripts/sync_site_kit_test.py`: unit tests for `sync()`, covering real file copying and writing `SOURCE_SHA` in the target.
- `scripts/build-site-meta.py`: sitemap / search index generator.
- `scripts/build_site_meta.py`: import shim re-exporting `build_meta` / `parse_meta`.
- `scripts/build_site_meta_test.py`: unit tests for `build_meta()`.
- `requirements.txt`: MkDocs site build dependencies (Material theme, versioning, and extensions).
- `.gitattributes`: enforces LF line endings to avoid spurious cross-platform diffs after copying.

## Versions and validation

Builds use Python 3.11 and Node 22. After modifying `requirements.txt`, regenerate the lock with `uv pip compile requirements.txt --universal -o requirements.lock`. `npm ci` uses `package-lock.json`. A consumer's `site-kit.lock` stores the toolkit's full commit SHA; publish the corresponding commit before updating it. Use `--local` for local cross-repo integration against unpublished commits.

```sh
python -m pip install -r requirements.lock
npm ci
python -m unittest discover -s scripts -p '*_test.py'
node --test scripts/check-site.test.mjs
npx playwright install chromium
```

`check-site.mjs` checks source files, `build-site-meta.py` validates pages and generates indexes, and `check-output.py` compares final output. `tests/rendered.spec.mjs` accepts the site output directory and an optional screenshot directory. KaTeX assets come from version-pinned npm packages and retain their distribution licenses; regenerate the associated checksums when updating them.

## License

Copyright (c) 2026 NewtonRank (理秩科技). Code, scripts, and templates in this repository are licensed under the [Apache License 2.0](https://www.apache.org/licenses/LICENSE-2.0); see [LICENSE](LICENSE) and [NOTICE](NOTICE). Documentation text originating from the NML specification and book remains under CC BY 4.0, and third-party assets (such as KaTeX, MIT) retain their respective licenses.
