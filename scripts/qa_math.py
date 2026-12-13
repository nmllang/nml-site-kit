"""A15 全书数学/渲染 QA —— 一次性报告全部不变量。

用法：python qa_math.py [目标文件]
"""
import pathlib
import re
import sys
import collections

TARGET = sys.argv[1] if len(sys.argv) > 1 else "NML_理论与实践_A15_教学版全书.md"
P = pathlib.Path(TARGET)
raw = P.read_bytes()
assert b"\r\n" not in raw, "含 CRLF：%d" % raw.count(b"\r\n")
lines = raw.decode("utf-8").split("\n")

BS_LP, BS_RP = "\\" + "(", "\\" + ")"
BS_LB, BS_RB = "\\" + "[", "\\" + "]"
TAG = "\\" + "tag{"

# ---------- 区域标记 ----------
kind = []
state = None
for l in lines:
    s = l.rstrip()
    if state == "fence":
        kind.append("fence")
        if s.strip() == "```" or s == "```":
            state = None
        continue
    if state == "display":
        kind.append("math")
        if s.strip() == "$$":
            state = None
        continue
    if s.startswith("```"):
        kind.append("fence")
        state = "fence"
        continue
    if s.strip() == "$$":
        kind.append("math")
        state = "display"
        continue
    kind.append(None)

d = [i for i, l in enumerate(lines) if l.strip() == "$$"]
assert len(d) % 2 == 0, "$$ 行数为奇数：%d" % len(d)
spans = [(d[k], d[k + 1]) for k in range(0, len(d), 2)]

print("行数:", len(lines), " CRLF: 0")
print("显示块:", len(spans), " $$ 独占行:", len(d))

# ---------- 1. 无残留旧定界符 ----------
bad = []
for i, l in enumerate(lines):
    if kind[i] == "fence":
        continue
    if l.strip() in (BS_LB, BS_RB) or BS_LP in l or BS_RP in l:
        bad.append((i + 1, l.strip()[:70]))
print("残留 \\( \\) 或独立\\[ \\] :", len(bad), bad[:5])

# ---------- 2. 边界空行（按开/闭分别判） ----------
be = []
for k, i in enumerate(d):
    if k % 2 == 0:
        if not (i > 0 and lines[i - 1].strip() == ""):
            be.append(("开", i + 1))
    else:
        if not (i + 1 < len(lines) and lines[i + 1].strip() == ""):
            be.append(("闭", i + 1))
print("$$ 边界空行异常:", len(be), be[:5])

# ---------- 3. 块内不得含 $ / 反引号 ----------
bi = []
for a, b in spans:
    for j in range(a + 1, b):
        if "$" in lines[j] or "`" in lines[j]:
            bi.append((j + 1, lines[j].strip()[:60]))
print("$$ 块内含 $ 或反引号:", len(bi), bi[:5])

# ---------- 4. 环境与花括号配平 ----------
env_bad, br_bad = [], []
for a, b in spans:
    txt = "\n".join(lines[a + 1:b])
    if sorted(re.findall(r"\\begin\{([^}]*)\}", txt)) != sorted(re.findall(r"\\end\{([^}]*)\}", txt)):
        env_bad.append(a + 1)
    t2 = txt.replace("\\{", "").replace("\\}", "")
    if t2.count("{") != t2.count("}"):
        br_bad.append(a + 1)
print("环境不配平块:", len(env_bad), " 花括号不配平块:", len(br_bad), env_bad[:5], br_bad[:5])

# ---------- 5. 公式编号（D 方案）：必须全在显示块内、位于块末行、编号唯一 ----------
# D 方案：块内最后一行为 \qquad\qquad\text{（N）}，不再使用 \tag。
NEWNUM = "\\" + "qquad\\qquad\\text{（"
tags = [i for i, l in enumerate(lines) if TAG in l]
inblk = set()
for a, b in spans:
    for j in range(a, b + 1):
        inblk.add(j)
outside = [i + 1 for i in tags if i not in inblk]
nums = [i for i, l in enumerate(lines) if NEWNUM in l]
num_outside = [i + 1 for i in nums if i not in inblk]
notlast = []
for a, b in spans:
    t = [j for j in range(a + 1, b) if NEWNUM in lines[j]]
    if t and t[-1] != b - 1:
        notlast.append(a + 1)
labs = re.findall("\\\\qquad\\\\qquad\\\\text\\{（([^）]*)）\\}", "\n".join(lines))
dup = [k for k, v in collections.Counter(labs).items() if v > 1]
tagtext = [i + 1 for i, l in enumerate(lines) if kind[i] != "fence" and "\\tag" in l]
print("编号行:", len(nums), " 块外:", len(num_outside), " 不在块末:", len(notlast),
      " 重复:", len(dup), " 残留 \\tag 行:", len(tagtext), tagtext[:3])
assert not tags and not num_outside and not notlast and not dup and not tagtext

# ---------- 6. 行内公式：零间隔相邻 / 内侧空格 / 含环境 ----------
adj, sp, env_in = [], [], []
for i, l in enumerate(lines):
    if kind[i] == "fence" or l.strip() == "$$":
        continue
    for m in re.finditer(r"\$([^$]*)\$", re.sub(r"`[^`]*`", "", l)):
        c = m.group(1)
        if c != c.strip() or c == "":
            sp.append((i + 1, m.group(0)[:50]))
        if "\\begin" in c or "\\end" in c or TAG in c:
            env_in.append((i + 1, c[:50]))
    body = re.sub(r"`[^`]*`", "", l)
    if re.search(r"\$\)?\$", body.replace("$$", "")):
        adj.append(i + 1)
print("行内公式内侧空格:", len(sp), " 含环境/\\tag:", len(env_in), " 零间隔相邻行:", len(adj), sp[:3], env_in[:3])

# ---------- 7. 正文 $ 奇偶 ----------
odd = []
for i, l in enumerate(lines):
    if kind[i] is not None:
        continue
    if re.sub(r"`[^`]*`", "", l).count("$") % 2 == 1:
        odd.append((i + 1, l.strip()[:80]))
print("正文 $ 为奇数的行:", len(odd), odd[:5])

# ---------- 8. 表格行内公式含 | ----------
tb = []
for i, l in enumerate(lines):
    s = l.strip()
    if kind[i] is None and s.startswith("|") and s.endswith("|"):
        for m in re.finditer(r"\$([^$]*)\$", re.sub(r"`[^`]*`", "", l)):
            if "|" in m.group(1):
                tb.append((i + 1, m.group(0)[:50]))
print("表格行内公式含 |:", len(tb), tb[:5])

# ---------- 9. 围栏 ----------
c, o = collections.Counter(), None
for l in lines:
    s = l.rstrip()
    if s.startswith("```"):
        if o is None:
            o = s
            c[s] += 1
        elif s == "```":
            o = None
print("围栏:", dict(c), " 未闭合:", o)

# ---------- 10. 数学区/代码区之外的游离反斜杠 ----------
res = collections.Counter()
det = []
for i, l in enumerate(lines):
    if kind[i] is not None:
        continue
    body = re.sub(r"\$[^$]*\$", "", re.sub(r"`[^`]*`", "", l))
    if "\\" in body:
        m = re.search(r"\\[a-zA-Z]*", body)
        res[m.group(0) if m else "(裸反斜杠)"] += 1
        det.append((i + 1, l.strip()[:70]))
print("正文游离反斜杠:", dict(res))
for x in det[:30]:
    print("   L%-6d %s" % x)

# ---------- 11. 结尾 ----------
print("文件结尾:", repr(raw.decode("utf-8")[-15:]))
