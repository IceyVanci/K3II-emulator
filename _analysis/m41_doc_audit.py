# -*- coding: utf-8 -*-
"""E54 文档/代码 grep 审计：找出仍以旧说法出现、且附近没有更正标记的命中。

旧说法（E37–E39 / E53，已被 E54 更正）：
  AP=2 仅特权 / 仅特权页 / 只看 XN / 两条都阻止 / 清 XN 顺带放松 AP / 边界 15 / DACR 全 client / AP 不参与 …
规则：命中行 ±6 行窗口内出现 E54 / 更正 / 作废 / 旧说 / 不得 / 无效 / 对照 等标记 → 视为「已解释」；否则「未解释」。
用法：& $PY -u _analysis/m41_doc_audit.py [--all]
返回码：0 = 无未解释命中；1 = 有未解释命中。
"""
import pathlib
import re
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ROOT = pathlib.Path(__file__).resolve().parent.parent

SKIP_DIRS = {".git", "__pycache__", ".pytest_cache", "_ghidra", "_ghidra2", "_ghidra3",
             "_ghidra_scripts", "_research", "_checkpoints", "docs/images", "refs",
             "pytest-cache-files-kfjtjjyy", "pytest-cache-files-twnn_17f"}
# 2026-12-20: "refs" added — _analysis/refs is gitignored scratch (portable/soak/audit extract);
# after root cleanup it holds ~1.2GB of clean-clone extracts (thousands of md/py) -> skip to keep doc_audit fast.
PATTERNS = [
    ("AP=2-仅特权", re.compile(r"AP\s*=\s*2\s*[（(]?\s*仅特权")),
    ("AP=2-仅特权-变体", re.compile(r"AP=2[^\n]{0,10}仅特权")),
    ("仅特权页/仅特权可访问", re.compile(r"仅特权页|仅特权可访问")),
    ("只看/只判 XN", re.compile(r"只[看判按]\s*XN|只执行\s*XN")),
    ("两条都阻止", re.compile(r"两条都阻止|两条都挡|两边都阻止|两边都会\s*fault")),
    ("顺带放松 AP", re.compile(r"顺带放松")),
    ("边界 15", re.compile(r"边界\s*(第\s*)?15|第\s*15\s*条")),
    ("DACR 全 client", re.compile(r"全\s*client|0xFFFFFFFF[^\n]{0,14}全\s*client")),
    ("AP 不参与/不按 AP", re.compile(r"AP\s*不参与|不按\s*AP|没有按\s*AP|不按 AP 判")),
    ("真机 AP=2 挡 User", re.compile(r"真机[^\n]{0,14}AP=2[^\n]{0,14}(挡|拒绝|阻止)")),
    ("AP=2 仍拒绝", re.compile(r"AP=2\s*仍(拒绝|挡|阻止)")),
    ("Unicorn 无法执行 AP=2 页", re.compile(r"无法执行\s*AP=2\s*页")),
]
ALLOW_MARKERS = ("E54", "更正", "作废", "旧说法", "旧说", "不得再引用", "不得引用", "无判别力", "无效", "对照",
                 "已改", "不再引用", "错的", "错。", "反例", "反证", "不成立", "旧读法", "旧归因", "误读", "标错")
WINDOW = 6

def iter_files():
    for ext in ("*.md", "*.py"):
        for p in ROOT.rglob(ext):
            if any(part in SKIP_DIRS for part in p.parts):
                continue
            if p.name in ("m41_doc_audit.py",):
                continue
            yield p

def main():
    show_all = "--all" in sys.argv
    hits = []
    for p in sorted(iter_files()):
        try:
            lines = p.read_text(encoding="utf-8", errors="replace").splitlines()
        except Exception:
            continue
        for i, line in enumerate(lines):
            for name, pat in PATTERNS:
                if not pat.search(line):
                    continue
                lo, hi = max(0, i - WINDOW), min(len(lines), i + WINDOW + 1)
                ctx = "\n".join(lines[lo:hi])
                explained = any(m in ctx for m in ALLOW_MARKERS)
                hits.append((p.relative_to(ROOT).as_posix(), i + 1, name, explained, line.strip()[:150]))
                break
    unexplained = [h for h in hits if not h[3]]
    explained = [h for h in hits if h[3]]
    print("E54 文档/代码审计：命中 %d 处（已解释 %d / 未解释 %d）" % (len(hits), len(explained), len(unexplained)))
    if show_all:
        for f, ln, name, ex, text in hits:
            print("  [%s] %s:%d (%s) %s" % ("OK" if ex else "!!", f, ln, name, text))
    if unexplained:
        print("\n未解释命中（需要改 / 加【E54 更正】块 / 列入允许清单）：")
        for f, ln, name, ex, text in unexplained:
            print("  ! %s:%d (%s) %s" % (f, ln, name, text))
    else:
        print("未解释命中：0 处 ✅（所有旧说法都已被改掉或更正块覆盖）")
    return 0 if not unexplained else 1

if __name__ == "__main__":
    sys.exit(main())
