
# -*- coding: utf-8 -*-
"""生成主文档的「独立文档索引」章节，写到 _analysis/_index.md。"""
import io, os, glob

def title_of(path):
    try:
        lines = io.open(path, encoding="utf-8", errors="replace").read().split("\n")
    except Exception:
        return "(读不出)"
    for ln in lines[:20]:
        s = ln.strip()
        if s.startswith("#"):
            return s.lstrip("# ").strip()
    for ln in lines[:20]:
        s = ln.strip()
        if s:
            return s[:70]
    return "(空)"

def esc(s):
    return s.replace("|", "/").replace("\n", " ")[:70]

out = []
out.append("")
out.append("---")
out.append("")
out.append("# 独立文档索引（2026-12-01 05:35 生成）")
out.append("")
out.append("> 主文档第 12–59 章在 2026-12-01 05:20 的截断事故中丢失，")
out.append("> **但内容本体都在下列独立文档里**。需要细节时按主题查这里。")
out.append("")
out.append("## docs/ —— 成篇文档")
out.append("")
out.append("| 文件 | 字节 | 标题 |")
out.append("|---|---|---|")
for p in sorted(glob.glob("docs/*.md")):
    if p.endswith(".bak"):
        continue
    out.append("| %s | %d | %s |" % (os.path.basename(p), os.path.getsize(p), esc(title_of(p))))
out.append("")
out.append("## _analysis/ —— 专题报告")
out.append("")
out.append("| 文件 | 字节 | 标题 |")
out.append("|---|---|---|")
for p in sorted(glob.glob("_analysis/*.md")):
    out.append("| %s | %d | %s |" % (os.path.basename(p), os.path.getsize(p), esc(title_of(p))))
out.append("")
out.append("## 关键文档直达")
out.append("")
out.append("| 想知道什么 | 看哪份 |")
out.append("|---|---|")
out.append("| 当前状态 | 本文件第 0 章 + docs/PENTAX-K3II-当前入口-2026-12-01.md |")
out.append("| 下一步计划 | docs/PENTAX-K3II-下一阶段方向与计划-v2.0-2026-12-01.md |")
out.append("| 显示通路寄存器与帧缓冲 | _analysis/P6-display-surface.md |")
out.append("| GPIO 与按键候选 | _analysis/P10-gpio-table.md、P11-gpio-descriptor.md |")
out.append("| 轮询/回调链 | _analysis/P12-poll-chain.md |")
out.append("| 存储通路 | _analysis/P5-storage-surface.md |")
out.append("| 堆区与 RAM 布局 | _analysis/P4a-heap-regions.md |")
out.append("| 中断与定时器 | docs/PENTAX-K3II-中断与定时器-2026-11-28.md |")
out.append("| 空闲态 / WFI | docs/PENTAX-K3II-空闲态分析-2026-11-28.md、PENTAX-K3II-WFI与空闲-v0.7.md |")
out.append("| 控制台突破 | docs/PENTAX-K3II-控制台突破-2026-11-28.md |")
out.append("| GFX 项目借鉴 | docs/PENTAX-K3II-GFX借鉴分析-2026-11-29.md |")
out.append("| 按键路径调查 | _analysis/s1_keypath.md、recon_key_protocol.md |")
out.append("| 同步对象 | _analysis/s2_syncobj.md |")
out.append("| LV 闸门与缺陷 | _analysis/s3_lvgate.md、lv_fix_2026-12-01.md |")
out.append("| 成像前端逆向 | _analysis/recon_imaging_frontend.md |")
out.append("| 显示链路 | _analysis/display_chain_2026-12-01.md |")
out.append("")
text = "\n".join(out)
io.open("_analysis/_index.md", "w", encoding="utf-8", newline="\n").write(text)
print("生成 %d 字节" % len(text.encode("utf-8")))
