# -*- coding: utf-8 -*-
"""测试数量 320 -> 323（肩屏快门行 +3）。读-校验-写分三步。"""
import io, os, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TARGETS = ["README.md",
    "docs/PENTAX-K3II-当前入口-2026-12-05.md",
    "docs/PENTAX-K3II-三阶段实施计划-v11.0-2026-12-09.md",
    "docs/PENTAX-K3II-与GFX对比及虚拟界面工作量-2026-12-08.md",
    "docs/PENTAX-K3II-分析与总结-v10.0-2026-12-08.md",
    "docs/PENTAX-K3II-技术报告-2026-12-08.md",
    "docs/PENTAX-K3II-缺失项总表-2026-12-05.md",
    "docs/PENTAX-K3II-自主长程计划-v12.0-2026-12-09.md",
    "docs/PENTAX-K3II-收口-v13.0-2026-12-09.md"]
PAIRS = [("320 项", "323 项"), ("测试 320 → ≥350", "测试 323 → ≥350")]
for rel in TARGETS:
    p = os.path.join(ROOT, rel)
    text = io.open(p, encoding="utf-8").read()
    if len(text) < 500:
        raise SystemExit("拒绝改写：%s 只有 %d 字节" % (rel, len(text)))
    new = text
    for old, rep in PAIRS:
        new = new.replace(old, rep)
    if new != text:
        with io.open(p, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(new)
        print("OK %s" % rel)
print("done")
