# nml-site-kit

[English](README.md) | 简体中文

共享站点工具包，供 `nml-spec/` 与 `nmllang.github.io/` 等消费方通过**复制**方式引入，不使用 symlink/junction。工具包自身是独立 Git 仓库。

## 消费方式

在消费方仓库根目录执行：

```bash
python ../nml-site-kit/scripts/sync-site-kit.py
```

脚本会把当前工具包复制到执行目录下的 `site-kit/`，覆盖已有目标目录，忽略 `.git`、`__pycache__`、`*.pyc` 和 `node_modules`，并在目标中写入 `SOURCE_SHA` 记录工具包的完整提交号（取不到时写入 `unknown`）。

也可在 Python 中调用：

```python
from sync_site_kit import sync

sync(Path("../nml-site-kit"), Path("site-kit"))
```

## 模块用途

- `scripts/sync-site-kit.py`：同步入口；提供 `sync()`、`source_sha()` 和命令行 `main()`，把工具包复制到消费方。
- `scripts/sync_site_kit.py`：Python 导入兼容层。因连字符不能出现在模块名中，测试与 Python 调用方通过 `sync_site_kit` 导入，再转调上面的脚本。
- `scripts/sync_site_kit_test.py`：`sync()` 的单元测试，覆盖真实文件复制与目标 `SOURCE_SHA` 写入。
- `scripts/build-site-meta.py`：sitemap / 搜索索引生成器。
- `scripts/build_site_meta.py`：import shim，转出 `build_meta` / `parse_meta`。
- `scripts/build_site_meta_test.py`：`build_meta()` 的单元测试。
- `requirements.txt`：MkDocs 站点构建依赖（含 Material 主题、版本管理和扩展）。
- `.gitattributes`：统一 LF 换行，避免复制后跨平台产生无关 diff。

## 版本与验收

构建使用 Python 3.11 与 Node 22。修改 `requirements.txt` 后用 `uv pip compile requirements.txt --universal -o requirements.lock` 重建锁。`npm ci` 使用 package-lock.json。消费仓的 `site-kit.lock` 保存工具包完整提交号，更新时须先发布对应提交。本地尚未提交的联调可用 `--local`。

```sh
python -m pip install -r requirements.lock
npm ci
python -m unittest discover -s scripts -p '*_test.py'
node --test scripts/check-site.test.mjs
npx playwright install chromium
```

`check-site.mjs` 检查源文件，`build-site-meta.py` 校验页面并生成索引，`check-output.py` 比对最终产物。`tests/rendered.spec.mjs` 接受站点输出目录和可选截图目录。KaTeX 资源来自锁定版本的 npm 包，保留发行许可，更新时一起重建以下摘要。

## 许可证

版权所有 (c) 2026 NewtonRank (理秩科技)。本仓库的代码、脚本与模板采用 [Apache License 2.0](https://www.apache.org/licenses/LICENSE-2.0)，见 [LICENSE](LICENSE) 与 [NOTICE](NOTICE)。引自 NML 规范与书稿的文档正文仍适用 CC BY 4.0；第三方资源（如 KaTeX，MIT）保留各自原许可。
