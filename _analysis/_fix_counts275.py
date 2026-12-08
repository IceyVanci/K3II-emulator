# -*- coding: utf-8 -*-
"""把文档里的测试数量从 267 更新到 275（新增肩屏 8 项）。"""
import io, os, sys, re, glob
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
targets=["README.md","docs/PENTAX-K3II-当前入口-2026-12-05.md",
         "docs/PENTAX-K3II-三阶段实施计划-v11.0-2026-12-09.md",
         "docs/PENTAX-K3II-与GFX对比及虚拟界面工作量-2026-12-08.md",
         "docs/PENTAX-K3II-分析与总结-v10.0-2026-12-08.md",
         "docs/PENTAX-K3II-技术报告-2026-12-08.md",
         "docs/PENTAX-K3II-缺失项总表-2026-12-05.md",
         "docs/PENTAX-K3II-自主长程计划-v12.0-2026-12-09.md"]
tf=sorted(glob.glob(os.path.join(ROOT,"tests","test_*.py")))
tl=sum(sum(1 for _ in io.open(f,encoding="utf-8")) for f in tf)
for rel in targets:
    p=os.path.join(ROOT,rel); text=io.open(p,encoding="utf-8").read(); before=text
    text=text.replace("267 项","275 项").replace("240 项","275 项")
    text=text.replace("40 个 py","41 个 .py").replace("40 个 .py","41 个 .py")
    text=text.replace("3,885 行 / 267 项","%s 行 / 275 项" % format(tl,","))
    text=text.replace("测试 267 → ≥290","测试 275 → ≥300")
    if text!=before:
        io.open(p,"w",encoding="utf-8",newline="\n").write(text)
        print("OK %-56s（测试文件 %d 个 / %d 行）" % (rel,len(tf),tl))
    else:
        print("-- %-56s 无需修改" % rel)
