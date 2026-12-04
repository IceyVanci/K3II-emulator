
# -*- coding: utf-8 -*-
"""扫描 docs/ 与 _analysis/ 的独立文档，生成一份可回填主文档的索引。"""
import io, os, glob

def head_lines(path, n=6):
    try:
        lines = io.open(path, encoding="utf-8", errors="replace").read().split("\n")
    except Exception:
        return []
    out = []
    for ln in lines:
        s = ln.strip()
        if s.startswith("#") or (s and not out):
            out.append(s)
        if len(out) >= n:
            break
    return out

def table(folder, pattern):
    rows = []
    for p in sorted(glob.glob(os.path.join(folder, pattern))):
        if p.endswith(".bak"):
            continue
        size = os.path.getsize(p)
        hs = head_lines(p, 3)
        title = ""
        for h in hs:
            if h.startswith("#"):
                title = h.lstrip("# ").strip()
                break
        if not title:
            title = hs[0] if hs else "(无标题)"
        rows.append((os.path.basename(p), size, title[:60]))
    return rows

print("=== docs/ ===")
for name, size, title in table("docs", "*.md"):
    print("  %-52s %8d  %s" % (name, size, title))
print("")
print("=== _analysis/ 报告 ===")
for name, size, title in table("_analysis", "*.md"):
    print("  %-52s %8d  %s" % (name, size, title))
