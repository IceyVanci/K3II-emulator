# -*- coding: utf-8 -*-
"""把误插到 §3 前面的 §4 挪到文件末尾（读-断言-写分离）。"""
import io
p = "docs/PENTAX-K3II-自主推进-2026-12-13.md"
txt = io.open(p, encoding="utf-8").read()
assert len(txt) > 5000, "读出来的内容太短，拒绝写"
start = txt.find("---\n\n## §4 第二小时")
assert start > 0, "找不到 §4 块"
end = txt.find("## §3 第一小时小结", start)
assert end > start, "找不到 §3 头"
block = txt[start:end]
rest = txt[:start] + txt[end:]
assert block.startswith("---") and "## §4 第二小时" in block
out = rest.rstrip("\n") + "\n\n" + block.strip("\n") + "\n"
io.open(p, "w", encoding="utf-8", newline="\n").write(out)
print("moved; new length", len(out))
print("order:", [ln[:24] for ln in out.splitlines() if ln.startswith("## §")])
