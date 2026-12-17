# m56：独立审查（m55_v18_review）后的修正 —— 口径/计数/守护/文档（2026-12-17 03:58–04:0x 本机）

> 输入：`_analysis/m55_v18_review.md`（diff-reviewer，03:30–03:47 只读审查；无功能性 bug；3 项必须修 M1–M3 + 建议 S1–S8）。
> 本轮 v18.0 收口前修正；测试收集仍 **518**（同一批测试加强断言，未增减用例数）。

## 0. 一句话

- **M1 已修**：按手册 p.12 编号图，`STATUS_LIST_ONLY` 改为 **3 项**（#3 Digital Filter/HDR Capture/Pixel Shift Resolution、#21 Drive Mode、#24 Custom Image），**23/26** 项有近似呈现；#2 AE Lock（顶栏星标）、#26（右下卡图标+2000）、#11（EV 框左上 ±）计为已画。代码常量/docstring、测试、README §0.5.2、入口、推进记录、m53 报告全部同步并加更正块。
- **M2 已修**：m51 计数——`--camera` 实为 **15 次点击**（15 行/15 帧）；LIVE 共 5 次点击 = 1 次未生效 + **4 次成功**（03:18:21 进、03:18:53 退、03:18:55 进、03:18:58 退）。m51 报告/README/入口/推进记录改齐。
- **M3 已修**：入口 2026-12-16 顶部计划状态改「已执行并收口」；§8 改成已收口清单（518/verify/新入口）；README 顶部/§0.5.2 标题与内容更新（m45→m56，补 m55/m56，删「--fast 待复测」）。
- 建议项：自检「四种屏幕源」/标签；m44 §4.1 追记；m49 预览注；`wrap_label` 字体回退像素守护；Live View 竖线右移不穿 +1.7EV；select→LIVE→select 与 SOURCES 双标补测。

## 1. 必须修项（对照审查）

| # | 审查问题 | 修法（实测落地） |
|---|---|---|
| **M1** | 手册编号图 #2 星标、#26 右下图标+2000 均已画，却称「5 项只列名未画」；真正无图元是 #3/#21/#24 | `realscreen.STATUS_LIST_ONLY = ("Digital Filter/HDR Capture/Pixel Shift Resolution", "Drive Mode", "Custom Image")`；注释/docstring 写 23 呈现 + 3 只列名并注明 #2/#26/#11/#14↔#23 对调；`test_status_drawn_field_coverage_is_honest` 改 3/23 并断言 AE Lock/Operation guide(全文)/Flash Exposure Compensation in drawn；README/入口/推进/m53 报告改 3/23 |
| **M2** | 「后 5 次成功」实为 4 次；camera「14 次」实为 15 次 | m51 报告：15 次点击（列出 15 键序）+「5 次 LIVE 点击 = 1 未生效 + 4 成功（03:18:21/53/55/58）」；README top、入口 §8、推进 §5/§6 同步改 4/15（旧稿叙述保留在更正行中） |
| **M3** | 入口 :5 / §8 / README 顶部过期 | 入口 line5 →「已执行并收口」；§8 改「12-17 v18.0 已收口（m56 后）」并更新 518 / 4 次成功 / 3 项 / 收口项 [x]；README line5 指新入口/收口、line8 全量 518、line9 已收口、line10 补 m55/m56、§0.5.2 标题 m45→m56 |

## 2. 建议项（S1–S8）落地

| 项 | 落地 |
|---|---|
| S1 README 顶部/§0.5.2 同步 | 见 M3；§0.5.2 Status row 改 23/26 + 3 只列名（#2/#26/#11/#14↔#23 说明），实点行改 4 次/15 次 + m56；m52 改「--fast 31.7 s 四绿」；m53 标题双标「印刷 p.10（PDF p.12）」 |
| S2 入口命令/措辞 | 入口 12-16 :92/? 的 usage 行已为四屏；selfcheck 等见 S3 |
| S3 run_ui/selfcheck 措辞 | `_selfcheck` docstring「四种屏幕源」；标签「真机状态屏（手册字段/近似版式复刻）」；`--selfcheck` help「依次抓四种屏幕源」；实测输出该标签、4 源全 OK |
| S4 补测 | `test_liveview_screen...` 加 select→LIVE→select（回 select，caption=CAPTION_SELECT）；`test_captions_and_info_pages...` 扩到四页 SOURCES 双标（p.10/12、p.12/14、p.13/15、p.11/13） |
| S5 m44 §4.1 旧表 | m44 报告加 **§7 追记（m47–m56）**：页码双标；selection 非一屏 6 项（取景器 4 / Live View 2，G 进入）；字段表以 m47/m48 为准；旧文保留为当时读法 |
| S6 wrap 字体回退 | `render_panel`：`while size > 4 and any(d.textlength(ln, font=_font(size)) > 100 ...)` 自动降字号（正常 Arial 7px 最大 81px；默认位图回退更宽时降到 ≤6px）；测试加 `textlength(..., _font(7)) <= 100` + `render_panel().size` |
| S7 Live View +1.7EV 被竖线穿 | 竖线 x 468→**474**、刻度 (470..478,165)；预览复核 +1.7EV 完整；liveview sha `09a3a2392a17 → c17401466729`（16539 B）；docs/images 重生成 |
| S8 e60 未跟踪 | soak e60 完成 3/3 后入账（`soak_result.json` 提交）；日志按 .gitignore 不入库 |

## 3. 实测（m56 后）

- 聚焦：`pytest tests/test_ui_realscreen.py tests/test_ui_matrix_keys.py tests/test_ui_keylabels.py -q -o addopts=` → **28 passed**（1.82 s；13+10+5）。
- collect：**518**（未变；测试条数 = 13 + 10 + 5 + … 504 def）。
- `sandbox_gate.py --fast` → **四项全通过 31.6 s**（04:03:5x；verify_all 20.2 s / verify_lv 10.7 s / consistency 0.7 s）。
- `run_ui.py --selfcheck` → 4 源全 OK（标签已更新；exit 0）。
- doc audit 162/162/**0**；consistency 一致（首次在 m56 改完后，'入口 518/README 518'）。
- 页 sha（m56 后）：status `cb26651370cb`（未变）/ panel `1b3f115698f8`（未变）/ select `88d332755a23`（未变）/ liveview **`c17401466729`**（竖线右移）。`docs/images` 已按 m54 脚本重生成；合图 `7b6b427aba43`。
- **全量 518 复测**：见 `m56_final_gate.md`（m56 后重新跑）。
- soak e60：3/3 ok（418 与 m55 前代码 5a8564e；m56 仅改显示/文档/断言，未改逻辑；e60 结果作为 v18 基础版稳定性入账）。

## 4. 边界

- 修正均为**事实/口径/文档/测试加强**，无功能行为变更（唯一像素变化：Live View 竖线右移 6px；Panel 仅在无 Arial 的字体回退环境降字号防溢出）。
- 3 个只列名字段未画（#3/#21/#24）；#2/#26/#11 按手册编号图计已画；#14/#23 位置对调近似；仍全是宿主近似、非固件像素。
- m55_v18_review.md 保留审查当时的旧事实（它记录的是修正前的状态），不回改；本报告为其闭环。

## 5. 追记（m59，v19.0）

- m56 的「3 项只列名/23 项呈现」在 m59 被补齐：#3/#21/#24 近似图形已画 + pixel guard，`STATUS_LIST_ONLY = ()` → **26/26**；测试 518→519；status/select/four 图与 sha 更新（`efca484d9370`/`714bd8c72b58`/`15e94501457e`）。见 `m59_status_icons.md`；本文件对应的 3/23 口径为 04:06 时点事实。
