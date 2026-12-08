# -*- coding: utf-8 -*-
"""一次性脚本：把文档里的测试数量 208 更新为 238（文件数 38->39，行数同步）。"""
import io, os, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

EDITS = [
    ("README.md", [("# 208 项", "# 238 项")]),
    ("docs/PENTAX-K3II-当前入口-2026-12-05.md",
     [("**208 项全绿**（2026-12-09 01:30：新增画布抽样/命中测试 2 项",
       "**238 项全绿**（2026-12-09 03:30：新增固件字库渲染 13 项、菜单页 14 项、固件字库屏幕源 6 项；此前画布抽样/命中 2 项")]),
    ("docs/PENTAX-K3II-分析与总结-v10.0-2026-12-08.md",
     [("**208 项全过**", "**238 项全过**"),
      ("保持 208 项全过", "保持 238 项全过"),
      ("38 个文件 208 项", "39 个文件 238 项")]),
    ("docs/PENTAX-K3II-技术报告-2026-12-08.md", [("# 4) 208 项", "# 4) 238 项")]),
    ("docs/PENTAX-K3II-与GFX对比及虚拟界面工作量-2026-12-08.md",
     [("38 个 .py（2,250 行 / 208 项）", "39 个 .py（3,477 行 / 238 项）")]),
    ("docs/PENTAX-K3II-三阶段实施计划-v11.0-2026-12-09.md",
     [("与 208 项测试", "与 238 项测试")]),
    ("docs/PENTAX-K3II-缺失项总表-2026-12-05.md", [("208 项测试", "238 项测试")]),
    ("docs/PENTAX-K3II-自主长程计划-v12.0-2026-12-09.md",
     [("测试 208 → ≥240", "测试 238 → ≥260"),
      ("# 当前 208 项，只许增加不许减少", "# 当前 238 项，只许增加不许减少")]),
]

for rel, pairs in EDITS:
    path = os.path.join(ROOT, rel)
    text = io.open(path, encoding="utf-8").read()
    for old, new in pairs:
        if old not in text:
            print("!! 未找到（跳过）%s : %r" % (rel, old[:40]))
            continue
        text = text.replace(old, new)
        print("OK %-58s %r -> %r" % (rel, old[:32], new[:32]))
    io.open(path, "w", encoding="utf-8", newline="\n").write(text)
print("done")
