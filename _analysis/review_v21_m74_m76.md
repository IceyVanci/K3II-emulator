# v21.0 首轮只读复核（m74 / m75 / m76） — diff-reviewer

> 2026-12-18 19:23–19:36 本机；仓库 `F:\gfx100s-emulator\pentax`；HEAD `a8c0c18`；范围 `513a84f..a8c0c18`（dd03ecf m74 / e3280d8 m75 / a8c0c18 m76）；复核开始工作树仅 root 未跟踪 `_analysis/av21/` 等。唯一写入本文件；未改 tracked；未并发跑全量。
> 轻量：`--collect-only`（0.19 s → 536）、5 条非 tmp 测试 normal（5 passed / 0.93 s）与 nofont（5 skipped / 0.07 s）、哈希/ink/bbox/BFS/切换模拟、doc grep。**未复核**：全量 gate（`m76_gate_full_536.txt` 读到 196 B header，仍被占用/未完成）、verify/doc audit/consistency、31 条整文件、31 条中其余 26 条的 nofont 结果（只复跑 5 条 skip 者）。

## 0. 结论与清单

**总评：未发现阻断；m74/m75/m76 实现与报告主要数字/哈希/测试均对得上，A 回归不变、LV/C 字段集与切换状态机成立。** 唯一实质遗留是 **v21 尚未收口的活跃文档旧口径**（应在 v21 收口前改，不是本次代码阻断）。

- **阻断：无。** A `e0759a4e8bcd` 未变、`CAPTION_PANEL` 未动、`PAGE_ORDER` 未动、Playback 语义未动；LV `dcf0486b6de0`、C `acf18b8f0e38`、variants `ada07d7de645` 均与报告/README 一致。
- **应修 D-1（文档，收口前必做）**：m76 后活跃文档仍留旧「只有 A 模式 / LiveView+C 未做」文案：`docs/PENTAX-K3II-当前入口-2026-12-18.md:42`（「Control Panel 自 m73 起是 A 模式 24/28 字段近似版式…不是 3 套模式全复刻」）与 `:67`（「…Control Panel 的 Live View/C 模式两套未做」）；`README.md:308` 的 §0.5.2 标题仍 `m45 → m73`（同表 `:321` 已写 m73/m76、顶部 `:5/:38` 已 536）；`docs/PENTAX-K3II-审计文档-2026-12-17.md` 全文仍 533/m73-only（`:20/:28/:36/:216` R4「Live View/C 模式两套未做」）。入口 `:14` 已改「v21 进行中 / 536 / m74/m75/m76」，因此同文出现「已写 536 + 又说 LV/C 未做」的局部矛盾。 → v21 收口时统一更新入口/审计/收口/README 标题（m76 报告 `:20` 已说明「全文收口时重写」，属已知待办）。
- **可选 N-1（文字）**：`_analysis/m76_panel_lv_c.md:27`「C floors 约 35–38%」实测 floor/actual = **33.7–38.5%**（#1 400/1119=35.7%…最低 #9? 实际 min 0.337；LV 的 31–39% 对 31.8–38.5%）。仅文字，不影响通过。
- **可选 N-2**：`m76_panel_lv_c.md:26` 只给 LV ink 实际值、未给 24 条 floors 表（floors 在测试里）；无碍；报告 `:15` 说「源 def 522」我们未另数（collect 536、realscreen 31 对）。

## 1. 重点核查 verdict

1. **A 输出/旧语义保持 — OK**。`render_panel()` 默认 A 分支代码未改，哈希 `e0759a4e8bcd`/19956 B 与 docs 图同字节；`CAPTION_PANEL` 与 `PANEL_A_*`、`PANEL_A_RECTS_GOLDEN`/`PANEL_A_TEXT_GOLDEN` 未动（A 文字 31 次、golden 31）。A vs LV 逐像素比对：**#16/#17 两个 rect 外差异像素 0**（LV 仅这两格不同）；`PAGE_ORDER` 未动；Playback 分支在 panel 分支前处理（`if self.page.startswith("pb_")` 先返回 `_handle_playback_key`），BFS 全状态 caption 0 mismatch（下条）。
2. **LV/C 字段与切换 — OK**。`PANEL_LV_IDS == PANEL_A_IDS` 24（1–22,27,28；23–26 未画）；`PANEL_C_IDS` 20 + `PANEL_C_OMITTED_IDS` 8=(5,10–14,19,22) → 并集=1..28、交集空；A∪LV∪C=1..28。C 3 行×5 列（row3 col5 空）、无宽值行；LV 仅 #16 人脸/#17 PEAK+OFF（A 的 AF.S+靶框被替换），其余 22 格一致。切换：仅 `page=="panel"` 时 4WL/4WR 循环（4WR A→LV→C→A；4WL A→C→LV→A），离开 panel（KEY8F→select、LIVE、PLAY）复位 A，进入/返回 panel 也 A；status/select/liveview 上 4WL/4WR 仍 False；Playback 内 4WL/4WR 旧语义仍真（4WR select 0→1）；panel 上 KEY90/KEY91/4WOK/AF/S1/S2 均 False（新 test 覆盖）。BFS（9 元组含 `panel_variant`，11 键）复算：**4920 状态、caption mismatch 0、非 panel 且 variant!=A 的条目 0**；panel 每变体 600 状态。
3. **新测试真抓回归 / fallback — OK**。A：31 条 `(fid,文字,(x,y),size,tone,anchor)` 逐条 + bbox 在自身 rect + 独立 `PANEL_A_RECTS_GOLDEN` + 整图 sha `e0759a4e8bcd`；LV：32 条文字 golden+bbox、24 ink floors、同 A rect golden、sha `dcf0486b6de0`；C：23 条文字 golden+bbox、20 rect golden、20 ink floors、空白带/col5 ink=0、非 BG 像素全部在 20 rect 并集（leaked=0）、#23 高亮像素、sha `acf18b8f0e38`；`_text` spy 捕获后恢复，确定性复渲染。**实测**：A/LV/C 文字调用数 31/32/23 与 golden 长度等；LV ink 实测与报告逐项吻合；C ink 实际={1:1119,2:786,3:189,4:650,6:192,7:208,8:175,9:190,15:178,16:159,17:203,18:129,20:376,21:165,23:300,24:196,25:221,26:212,27:1435,28:208} 与报告一致；LV floors 比例 31.8–38.5%、C 33.7–38.5%；C 空白带 ink 0、col5 ink 0、nonBG-leak 0；C #23 (54,64)=TEXT/(54,66)=40 与 #6 EDGE/PANEL 成立；A/LV #5 高亮同理。**fallback**：A/LV/C/status-ink/wrap 5 条在 `WINDIR=C:\__no_such_windir__` 下 **5 skipped**（0.07s），normal **5 passed**（0.93s）；与报告「正常 31 passed；无字体 26 passed,5 skipped」的 skip 名单一致（报告称全量 26+5 只部分复跑，整文件未重跑）。独立 rect golden 存在（C 与 A 都 `==` 实测）；`PANEL_A_TEXT_GOLDEN` 等确实逐字段（`set(ids)-{17,28}` 有字，C 22 字段有字）。
4. **文案/过度声称 — 基本 OK**。CAPTION_PANEL_LV/C 均含「印刷 p.12（PDF p.14）」「24/28 或 20/28」「未画/不画」「4WL/4WR 切变体为宿主演示」「宿主绘制…非固件像素」；README `:321` 写「三屏并集 28 非任一屏 28/28」「panel 页 4WL/4WR 循环…宿主演示（非真机切面板键）」「C #23 高亮推断」；m76 报告 `:33-34` 明列推断（C #23 高亮、#24/#25=10 单位、#18 单徽标、#20 FHD 归 Movie Pixels、#28 C 飞机/A·LV 借箭头、人脸=剪影近似、#21 SR 文字等）与边界（不是 28/28、非像素级、非固件像素）。未见把推断写成实测；仅「6 mode」类旧 OCR 名未再出现（本轮文档 call 是 A mode）。旧口径残留在 D-1（应修）。
5. **hash/计数 536 一致 — OK**。`--collect-only` → **536 tests collected in 0.19s**；`tests/test_ui_realscreen.py` def 31（=28+3）；README `:5/:38/:321`、入口 `:14/:50` 的 536 已同步（README/入口 first `**N 项**` 均 536）；A 旧 hash `e0759a4e8bcd`/19956 B，LV `dcf0486b6de0`/19936 B，C `acf18b8f0e38`/17108 B，variants `ada07d7de645`/43724 B (1472×386) — 现算与 docs 文件全等；`m76_report` 说 A 未变、LV/C hashes 与 previews 均对。**m76 全量 gate 文件当前只有 196 B header（仍被占用，未完成）**，未声称读取通过；README/入口明确写「v21 进行中/全量待收口」，不虚报。

## 2. 证据清单（命令输出）

```text
HEAD a8c0c18；diff 513a84f..a8c0c18：14 files, +914/-29（realscreen +200、tests +326、README、run_ui 1 行、m74–m76 报告、m74 设计、v21 计划、新图 3 张）。
collect: 536 tests collected in 0.19s；realscreen defs=31；normal 5 非 tmp：5 passed in 0.93s；nofont 同 5：5 skipped in 0.07s（skip 原因：wrap 100px / A / LV / C / status ink）。
hashes: A 19956 e0759a4e8bcd；LV 19936 dcf0486b6de0；C 17108 acf18b8f0e38；variants 43724 ada07d7de645 (1472×386)；docs 图与现渲染一致；A 旧图字节无变。
A vs LV：除 #16/#17 rect 外差异像素 0。
BFS(11 键, attrs 含 panel_variant)：4920 状态；caption mismatch 0；非 panel variant!=A 0；panel A/LV/C 各 600。
切换模拟：4WR A→LV→C→A、4WL A→C→LV→A；KEY8F/LIVE/PLAY 离开后回 panel 均 A；4WL/4WR 在 status/select/liveview False；Playback 4WL/4WR 旧行为（4WR 0→1）仍对。
LV ink 实测与 m76:26 一致；LV floors ratio min 0.318 max 0.385；C ink 与 m76:27 一致；C floors ratio 0.337–0.385；C blank band (10,218..264) ink=0、col5 (382..470,168..216) ink=0、nonBG outside union=0；C #23 高亮 (240,240,240)/(40,40,40)、#6 EDGE/PANEL 对；A/LV #5 顶边 TEXT 对。
文字调用数 A/LV/C=31/32/23 与 three goldens 等；A/LV/C tests normal 通过；`PANEL_A_RECTS_GOLDEN`/`PANEL_C_RECTS_GOLDEN` 与实现 rect 对。
README 首 **N 项**=536、入口首 **N 项**=536；README:308 标题 m45→m73（旧）；入口:42/:67 仍 A-only/「LV/C 未做」；审计文档仍 533 与 R4「LV/C 未做」；m76 gate log 仅 196 B（仍未完）。
```

## 3. 已验证 OK / 未复核

- OK：A 回归不变（sha、caption、PAGE_ORDER、Playback、A 31 文字 golden、A ink、A 高亮）；LV/C 24/28 与 20/28 字段、23–26/省略集、C 空白与高亮、切换/复位/隔离；新测试的 text/bbox/独立 rect/ink/hash/空白带断言；fallback skip；计数 536 与各 hash；m74/m75 小改（host_demo_only 仅 pb_select 为 True、select 页无；`fields_drawn` 注释未改值）。
- 未复核：`m76_gate_full_536.txt` 完整结果（当前 196 B）、verify_evening/doc audit/consistency、31 条整文件（仅 5 条 normal+nofont 实测）；C/LV 图标语义与 #23 高亮仅为页图推断（报告已声明）。

