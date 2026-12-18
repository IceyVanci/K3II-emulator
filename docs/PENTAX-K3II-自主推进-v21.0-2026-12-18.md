# PENTAX K-3 II 模拟器 · 自主推进记录 v21.0（2026-12-18 晚场）

> T0 **2026-12-18 18:41:55**（本机，用户“继续进行长程自主任务”）；起点 HEAD 513a84f（v20.0 收口，533 passed）；代码/测试 HEAD **a8c0c18**。goal `goal-df67c384-ca39-4472-a6cd-47a942da3658`。
> 计划：[自主长程计划 v21.0](PENTAX-K3II-自主长程计划-v21.0-2026-12-18.md)；收口：[收口 v21.0](PENTAX-K3II-收口-v21.0-2026-12-18.md)；入口：[当前入口 v21.0](PENTAX-K3II-当前入口-v21.0-2026-12-18.md)。

## 1. 时间线（Get-Date 本机）

| 时刻 | 事件 | 证据 |
|---|---|---|
| 18:41:55 | 用户指令；goal active；侦察 HEAD 513a84f clean / 533 collected | 本记录 |
| 18:43–18:49 | 写 v21 计划；分派 routea（LV/C 设计 task-9）与 av-investigator（AV task-10）；**m74** A 模式 31 文字 golden + bbox/归属 + sha；正常 28 passed、无字体 25+3 skip、仍 533 | dd03ecf；`_analysis/m74_panel_a_text_golden.md` |
| 18:44–19:27 | av-investigator 调查：最小复现、VEH、静态、e66 解析；19:27 交付报告；task-10 complete | `_analysis/m74_av_noise_investigation.md`、`_analysis/av21/` |
| 19:03–19:06 | **m75** `host_demo_only` 仅 pb_select；`fields_drawn` 注释；测试断言；不增计数 | e3280d8；`m75_info_field_semantics.md` |
| 19:03–19:09 | routea 交付 LiveView/C 两屏设计（24/28、20/28；4WL/4WR panel 页宿主循环；坐标/验收/风险） | `_analysis/m74_control_panel_live_c_design.md` |
| 19:10–19:23 | **m76** 实现：LV/C 渲染（A 不变）、panel_variant 切换/复位、info；+3 tests → 536；预览 3 张；README/help/docstring；正常 31 passed、无字体 26+5 skip；fast 41.1 s；doc audit/consistency 通过 | a8c0c18；`m76_panel_lv_c.md`、`m76_refresh_panel_variants.py` |
| 19:24–19:32 | **m76 全量 gate**：536 passed / 0 skipped / 490.90 s；四项 532.2 s；AV 148；exit 0 | `_analysis/m76_gate_full_536.txt` |
| 19:26–19:36 | diff-reviewer 复核（task 外）：无阻断；D-1 活跃文档旧口径；N-1 ratio、N-2 | `_analysis/review_v21_m74_m76.md` |
| 19:32:44–19:56:02 | **e67 soak**：3/3；每 run 536 passed；dur 504.88/491.66/400.80 s；mean 465.78；AV 148/run；source_dirty []；a8c0c18 | `_analysis/soak/e67/soak_result.json`、`m76_soak_e67.md` |
| 19:56–19:58 | verify_evening 16 OK；selfcheck 4 源 OK；demo exit 0 | `m76_verify_evening.txt` |
| 20:00–20:05 | 收口：新入口/收口/记录；README/审计/旧报告口径更新；AV 根因入档；commit **94e0df5** | 本记录/closure |
| 20:05–20:06 | **final clean-clone**（94e0df5）：3879=tracked 3877+2；collect 536；selfcheck OK；focused **46 passed**（3.63 s）；fast **34.7 s**；demo 0 | `_analysis/m76_clean_clone_v21_final.md` |

## 2. 已完成（按计划）

- **A1 / m74 A 模式证据加固**：`PANEL_A_TEXT_GOLDEN` 31 条（字段归属/文字/坐标/字号/色调/锚点）+ 每条 `d.textbbox` 必在自身 field rect 内 + 独立 `PANEL_A_RECTS_GOLDEN` + 整图 sha `e0759a4e8bcd`；保留 24 ink floors/#5 高亮/外圈。见 `m74_panel_a_text_golden.md`。
- **A2 / m75 审计遗留清理**：`pb_select` info 加 `host_demo_only=True`（`select_implemented` 保留兼容；非 Playback selection 无该键）；`fields_drawn` 注释 manifest；stale docstring 经 git grep 0 命中。见 `m75_info_field_semantics.md`。
- **A3 / AV 148 根因（m74）**：报告 `m74_av_noise_investigation.md`。**148 = 91 mem_map + 57 emu_start**；unicorn 2.1.4 Windows TCG lazy-commit（1 GB RESERVE，4 MB commit）；first-chance **write AV** 被 unicorn VEH（0x110a0 → VirtualAlloc commit 0x400000 @0x110d7）重试成功；仅 faulthandler 启用可见；e64/e65/e66/e67 共 12 次 run 均 148/661,798 B/exit 0；调用侧无安全消除（`UC_CTL_TCG_BUFFER_SIZE` <4 MB 变真 OSError，禁用）；**不改生产代码**。旧 crashhunt §6.1 栈顶口径已加更正（91+57），其 exit 0xC0000005 是另一机制。
- **A4 / m76 Control Panel LV/C**：详见 `m76_panel_lv_c.md`、`review_v21_m74_m76.md`；设计 `m74_control_panel_live_c_design.md`。真实 A 未变；LV 24/28（#16 人脸/#17 PEAK/OFF）、C 20/28（不画 5,10–14,19,22；row3col5 空）；host 4WL/4WR 循环（仅 panel；离开/进入复位 A）；info；测试 31 passed、无字体 26+5 skip；预览/哈希见报告。
- **A5 复核**：diff-reviewer 无阻断；D-1 由 v21 入口/审计/README/旧入口标注解决；N-1 ratio 改（LV 31.8–38.5%、C 33.7–38.5%）；N-2 无碍。

## 3. 验证

- 全量（m76）：**536 passed, 0 skipped, 1 warning in 490.90 s**（pytest 491.7 s）；verify_all 26.1 + verify_lv 13.7 + consistency 0.7 → **532.2 s**；AV 148；exit 0。
- e67：3/3，每 run 536；dur 504.88/491.66/400.80 s（mean 465.78）；AV 148/run；source_dirty []；head a8c0c18。
- focused：正常 31 passed；无字体 26 passed,5 skipped；collect 536；fast 41.1 s（verify_all 26.7 / verify_lv 13.7 / consistency 0.7；pytest SKIP）。
- verify_evening 16 OK / 0 FAIL；selfcheck 4 源；demo exit 0；doc audit 162/162/0；consistency 一致（收口后复跑）。

## 4. 诚实边界 / 未完成

- Control Panel 为宿主近似：C #23 高亮推断、#24/#25 单位、#18 单徽标、#20 FHD 归属、#28 飞机/A·LV 箭头、#20 质量星、#21 手形→SR、#3 ▶ 语义；三屏并集 28 不是任一屏 28/28；4WL/4WR 切变体是宿主演示非真机键。
- AV 已定位但未消除；未对全量 536 逐条 VEH 采 RVA（2 文件真实 VEH 18 条 + e66 逐条栈解析 91/57）；未测其它 unicorn 版本；`UC_CTL_TCG_BUFFER_SIZE` 危险勿用。
- 未改镜像/检查点/基线；未重开已结案逆向；未做竖直版式/Electronic Level/Display Off；均为项目自测+只读复核，非第三方。

## 5. 关键文件 / 提交

- 提交：`dd03ecf`（m74+计划）→ `e3280d8`（m75）→ `a8c0c18`（m76）→ 收口提交见 git log。
- 入口/收口/计划/记录；报告与证据见收口 §5。
