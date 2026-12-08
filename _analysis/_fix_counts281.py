# -*- coding: utf-8 -*-
"""把文档里的测试数量 275 更新到 281。

教训（2026-12-09 04:27）：上一条试图用单行表达式
    io.open(p,'w').write(io.open(p).read().replace(...))
一次性改 8 个文件，结果**接收者先被求值**、文件被截断为 0 字节，8 个文档全部清空
（靠 git checkout 恢复）。本脚本改成：先读完整文本，校验非空，再另开写句柄。
"""
import io, os, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TARGETS = [
    "README.md",
    "docs/PENTAX-K3II-当前入口-2026-12-05.md",
    "docs/PENTAX-K3II-三阶段实施计划-v11.0-2026-12-09.md",
    "docs/PENTAX-K3II-与GFX对比及虚拟界面工作量-2026-12-08.md",
    "docs/PENTAX-K3II-分析与总结-v10.0-2026-12-08.md",
    "docs/PENTAX-K3II-技术报告-2026-12-08.md",
    "docs/PENTAX-K3II-缺失项总表-2026-12-05.md",
    "docs/PENTAX-K3II-自主长程计划-v12.0-2026-12-09.md",
]
PAIRS = [("275 项", "281 项"), ("测试 275 → ≥300", "测试 281 → ≥310")]
for rel in TARGETS:
    p = os.path.join(ROOT, rel)
    text = io.open(p, encoding="utf-8").read()
    if len(text) < 500:
        raise SystemExit("拒绝改写：%s 只有 %d 字节，先把文件恢复回来" % (rel, len(text)))
    new = text
    for old, rep in PAIRS:
        new = new.replace(old, rep)
    if new != text:
        with io.open(p, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(new)
        print("OK %-56s %d -> %d 字节" % (rel, len(text), len(new)))
    else:
        print("-- %-56s 无需修改（%d 字节）" % (rel, len(text)))
