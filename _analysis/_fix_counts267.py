# -*- coding: utf-8 -*-
"""把文档里的测试数量更新到当前实测值：267 项 / 40 个测试文件 / 3,885 行；源码 53 文件 7,803 行。"""
import io, os, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EDITS=[
 ("README.md", [("# 240 项", "# 267 项")]),
 ("docs/PENTAX-K3II-当前入口-2026-12-05.md", [
   ("测试：**240 项全绿**（2026-12-09 03:30：新增固件字库渲染 13 项、菜单页 14 项、固件字库屏幕源 6 项",
    "测试：**267 项全绿**（2026-12-09 04:00：新增机壳层 27 项；此前 03:30 新增固件字库渲染 13 项、菜单页 14 项、固件字库屏幕源 6 项"),
   ("测试 **240 项**（39 个测试文件", "测试 **267 项**（40 个测试文件")]),
 ("docs/PENTAX-K3II-三阶段实施计划-v11.0-2026-12-09.md", [("与 238 项测试", "与 267 项测试")]),
 ("docs/PENTAX-K3II-与GFX对比及虚拟界面工作量-2026-12-08.md", [
   ("| 源文件 | **969 个 .kt** | 48 个 .py（5,037 行） |", "| 源文件 | **969 个 .kt** | 53 个 .py（7,803 行） |"),
   ("| 测试文件 | **479 个 .kt 测试** | 39 个 .py（3,477 行 / 238 项） |", "| 测试文件 | **479 个 .kt 测试** | 40 个 .py（3,885 行 / 267 项） |")]),
 ("docs/PENTAX-K3II-分析与总结-v10.0-2026-12-08.md", [
   ("**238 项全过**", "**267 项全过**"),
   ("保持 238 项全过", "保持 267 项全过"),
   ("39 个文件 238 项", "40 个文件 267 项")]),
 ("docs/PENTAX-K3II-技术报告-2026-12-08.md", [("# 4) 238 项", "# 4) 267 项")]),
 ("docs/PENTAX-K3II-缺失项总表-2026-12-05.md", [("238 项测试", "267 项测试")]),
 ("docs/PENTAX-K3II-自主长程计划-v12.0-2026-12-09.md", [
   ("# 当前 238 项，只许增加不许减少", "# 当前 267 项，只许增加不许减少"),
   ("测试 238 → ≥260", "测试 267 → ≥290")]),
]
for rel,pairs in EDITS:
    p=os.path.join(ROOT,rel)
    text=io.open(p,encoding="utf-8").read()
    for old,new in pairs:
        if old not in text:
            print("!! 未找到 %s :: %r" % (rel, old[:44])); continue
        text=text.replace(old,new)
        print("OK %-56s %r -> %r" % (rel, old[:30], new[:30]))
    io.open(p,"w",encoding="utf-8",newline="\n").write(text)
print("done")
