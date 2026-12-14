"""Build a minimal offline Material site and verify both lexers and math."""
from pathlib import Path
import shutil
import subprocess
import tempfile

with tempfile.TemporaryDirectory() as temp:
    root = Path(temp)
    shutil.copytree('mkdocs', root/'mkdocs')
    shutil.copytree('pygments', root/'pygments')
    shutil.copytree('assets', root/'docs/assets')
    (root/'mkdocs.yml').write_text('INHERIT: mkdocs/base.yml\nhooks: [mkdocs/hooks.py]\ntheme:\n  name: material\n  font: false\n')
    (root/'docs/index.md').write_text(r"""# Example

<div class="spec-status">draft</div>

$\beta_1^2$

$$
\begin{pmatrix} 1 & 2 \\ 3 & 4 \end{pmatrix}
$$

```nml
formula heat: domain
```

```ebnf
rule = { word } ;
```
""")
    subprocess.run(['mkdocs','build','--strict'],cwd=root,check=True)
    text = (root/'site/index.html').read_text('utf8')
    assert text.count('class="arithmatex"') == 2
    assert text.count('class="highlight"') == 2
    subprocess.run(['node','tests/rendered.spec.mjs',str(root/'site')],check=True)
