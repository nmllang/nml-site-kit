# nml-site-kit

共享站点工具包，供 `nml-spec/` 与 `nmllang.github.io/` 等消费方通过**复制**方式引入，不使用 symlink/junction。工具包自身是独立 Git 仓库。

## 消费方式

在消费方仓库根目录执行：

```bash
python ../nml-site-kit/scripts/sync-site-kit.py
```

脚本会把当前工具包复制到执行目录下的 `site-kit/`，覆盖已有目标目录，忽略 `.git`、`__pycache__`、`*.pyc` 和 `node_modules`，并在目标中写入 `SOURCE_SHA` 记录工具包的短提交号（取不到时写入 `unknown`）。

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

## 版本策略

依赖使用“带下界、封顶主版本”的范围约束，例如 `mkdocs>=1.6,<2`、`mkdocs-material>=9.5,<10`、`mike>=2.0,<3`。这样可获取兼容的修复与特性更新，同时避免主版本升级引入破坏性变更。消费方应在自己的环境中解析并锁定具体版本；升级依赖或工具包后先跑站点构建与测试，再提交更新。每次同步生成的 `SOURCE_SHA` 用于追踪本次复制对应的工具包版本。
