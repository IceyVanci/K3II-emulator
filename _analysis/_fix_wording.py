# -*- coding: utf-8 -*-
"""统一 B2 档措辞：代码注释与 CLI help 里旧的「固件绘制，宿主触发」改成正式标注语。"""
import io, os, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAIRS=[
 ("run_ui.py", [("B2 档：固件绘制，宿主触发", "B2 档：固件字库渲染 · 宿主触发（非自然调度）")]),
 ("k3ii/host/fwtext.py", [("所以本模块属于 **B2：固件绘制，宿主触发**", "所以本模块属于 **B2：固件字库渲染 · 宿主触发（非自然调度）**")]),
 ("k3ii/ui/fwmenu.py", [("本模块把这条路做成一个可用页面，并如实标注", "本模块把这条路做成一个可用页面，并如实标注为「固件字库渲染 · 宿主触发（非自然调度）」")]),
 ("k3ii/ui/screen.py", [("所以界面上必须写明这一句，不能冒充「自然调度」。", "所以界面上必须写明「固件字库渲染 · 宿主触发（非自然调度）」，不能冒充「自然调度」。")]),
]
for rel,pairs in PAIRS:
    p=os.path.join(ROOT,rel); text=io.open(p,encoding="utf-8").read(); hit=False
    for old,new in pairs:
        if old in text:
            text=text.replace(old,new); hit=True; print("OK %-24s %r" % (rel, old[:34]))
    if hit: io.open(p,"w",encoding="utf-8",newline="\n").write(text)
    else: print("-- %-24s 未找到旧措辞（可能已统一）" % rel)
print("done")
