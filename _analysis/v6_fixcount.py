
# -*- coding: utf-8 -*-
"""修正所有活跃文档里的测试数：149 -> 146（实测 pytest 输出 "146 passed"）。"""
import sys, pathlib
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ROOT = pathlib.Path(__file__).resolve().parent.parent
FIX = {
 "docs/PENTAX-K3II-当前入口-2026-12-04.md": [
   ("当前：测试 **149 项全绿**", "当前：测试 **146 项全绿**"),
 ],
 "docs/PENTAX-K3II-项目审计报告-2026-12-04.md": [
   ("& $PY -m pytest tests -q                     # 149 项",
    "& $PY -m pytest tests -q                     # 146 项"),
   ("31 个 test_*.py，146 个 def test_（pytest 收集 149 项）",
    "31 个 test_*.py，146 个 def test_（pytest 收集也是 146 项，无参数化展开）"),
   ("| 测试覆盖 | 🟡 | 149 项，但集中在引擎/板级语义",
    "| 测试覆盖 | 🟡 | 146 项，但集中在引擎/板级语义"),
   ("| pytest 全套（149 项） | 15+ |", "| pytest 全套（146 项） | 15+ |"),
   ("| 3 | 测试全绿 | & $PY -m pytest tests -q | 149 passed |",
    "| 3 | 测试全绿 | & $PY -m pytest tests -q | 146 passed |"),
 ],
 "docs/PENTAX-K3II-下一阶段方案-v4.0-2026-12-04.md": [
   ("| 测试 | 149 项，整夜跑 15 次 0 失败 | pytest |",
    "| 测试 | 146 项，整夜跑 15 次 0 失败 | pytest |"),
 ],
 "docs/PENTAX-K3II-进度与技术细节-2026-11-29.md": [
   ("撤回后：全仓 **149 项**测试全绿", "撤回后：全仓 **146 项**测试全绿"),
   ("& $PY -m pytest tests -q          # 149 项", "& $PY -m pytest tests -q          # 146 项"),
 ],
}
for rel, pairs in FIX.items():
    p = ROOT / rel
    s = p.read_text(encoding="utf-8")
    n = 0
    for a, b in pairs:
        if a in s:
            s = s.replace(a, b); n += 1
        else:
            print("  未命中: %s -> %s" % (rel, a[:50]))
    p.write_text(s, encoding="utf-8")
    print("%-70s 替换 %d 处" % (rel, n))
