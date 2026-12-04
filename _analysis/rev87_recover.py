
# -*- coding: utf-8 -*-
"""恢复主文档：把 _s60.._s64 重新接回去，并写清损失范围与替代来源。"""
import io, os

DOC = "docs/PENTAX-K3II-进度与技术细节-2026-11-29.md"
cur = io.open(DOC, encoding="utf-8").read()

NOTE = """
---

# 文档事故与恢复说明（2026-12-01 05:30）

## A. 发生了什么

2026-12-01 05:20 左右，用「读全文 → 拼接 → 回写」的方式往本文件追加一段更正记录。
读取工具在默认参数下只返回了文件的前一部分（约 3 万字符），却被当作全文写回，
导致本文件从 261,496 字符被截断到 30,619 字符。仓库没有 git，也没有备份。

## B. 丢了什么

被截掉的是 **12 章之后直到 59 章的全部内容**：

| 丢失范围 | 内容 |
|---|---|
| 第 13 章 | 版本与变更记录 |
| 第 14–58 章 | 攻坚日志（按时间顺序的现场记录，含大量被后续推翻的结论与更正标注） |
| 第 59 章 | 下一阶段方向与计划 v2.0 |

## C. 还在的（替代来源）

散落的调查记录并没有丢，它们本来就在独立文件里：

| 文件 | 覆盖的主题 |
|---|---|
| docs/PENTAX-K3II-总体现状-2026-11-29.md | 总体状态快照 |
| docs/PENTAX-K3II-启动阻塞点-2026-11-28.md | 启动阶段阻塞点分析 |
| docs/PENTAX-K3II-控制台突破-2026-11-28.md | 控制台输出突破全过程 |
| docs/PENTAX-K3II-中断与定时器-2026-11-28.md | 中断体系与定时器 |
| docs/PENTAX-K3II-空闲态分析-2026-11-28.md | 空闲态任务分析 |
| docs/PENTAX-K3II-内核时间基冻结-2026-11-28.md | 内核时间基 |
| docs/PENTAX-K3II-WFI与空闲-v0.7.md | WFI 语义 |
| docs/PENTAX-K3II-GFX借鉴分析-2026-11-29.md | GFX 项目的结构借鉴 |
| docs/PENTAX-K3II-M3可行性评估-2026-11-28.md | M3 可行性 |
| docs/PENTAX-K3II-阶段总结-2026-11-30.md | 阶段总结 |
| docs/PENTAX-K3II-下一阶段方向与计划-v2.0-2026-12-01.md | **第 59 章的完整原文，没有丢** |
| docs/PENTAX-K3II-当前入口-2026-12-01.md | 五分钟上手指南 |
| _analysis/s1_keypath.md | 按键路径调查 |
| _analysis/s2_syncobj.md | 同步对象调查 |
| _analysis/s3_lvgate.md | LV 闸门调查 |
| _analysis/recon_key_protocol.md | 按键协议逆向 |
| _analysis/recon_imaging_frontend.md | 成像前端逆向 |
| _analysis/display_chain_2026-12-01.md | 显示链路 |
| _analysis/event_gate_2026-12-01.md | 事件闸门 |
| _analysis/lv_fix_2026-12-01.md | LV 缺陷修复 |
| _analysis/hourly_01_0400.md / hourly_02_0500.md / hourly_03_0530.md | 每小时总结 |
| _analysis/status_2026-12-01_0420.md | 状态总结 |

## D. 教训（写进纪律）

1. **永远不要用「读全文 → 改 → 写回」的方式编辑大文件。** 用 edit 做定点替换。
2. 如果必须回写，先确认读回来的是全文（比较字符数与字节数）。
3. 重要文档改动前先复制一份 .bak。
4. 这个项目没有 git，所以上面三条不是建议，是硬要求。
"""

parts = [cur, NOTE]
for name in ("_s60.md", "_s61.md", "_s62.md", "_s63.md", "_s64.md"):
    p = os.path.join("_analysis", name)
    if os.path.exists(p):
        parts.append(io.open(p, encoding="utf-8").read())
        print("已接回", name, os.path.getsize(p), "字节")
    else:
        print("缺失", name)

out = "".join(parts)
io.open(DOC, "w", encoding="utf-8", newline="\n").write(out)
print("")
print("恢复后：%d 字符 / %d 字节" % (len(out), len(out.encode("utf-8"))))
