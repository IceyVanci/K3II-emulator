# m73（A7 拉伸）：Control Panel A 模式 24/28 字段近似版式（2026-12-18 04:54–05:04 本机）

> 依据：v20.0 A7 拉伸；设计 [m71_control_panel_design.md](m71_control_panel_design.md)（routea 只读，04:50）；v18 R4 / 独立审计“Control Panel 只是 4×7 字段索引格”。
> 一句话：把 Control Panel 从 **4×7 字段索引格** 换成手册 印刷 p.12/PDF p.14 **A 模式（A mode）画面** 的 480×320 宿主近似：**24/28 字段**（1–22,27,28；23–26 属 C 模式不画），5 列×3 行 + header/选中值行/底行；**#5 ISO AUTO Setting 值行高亮**；24 项 ink 守卫。**不是 28/28 在屏；Live View/C 模式两套未做；不是像素级**。

## 1. 改动

- `k3ii/ui/realscreen.py`：新常量 `PANEL_A_IDS`(24)、`PANEL_A_OMITTED_IDS`(23–26)、`PANEL_A_SELECTED_ID=5`、`PANEL_A_FIELD_RECTS`(24)；重写 `render_panel()`（5 列×3 行；#5 2px TEXT 边+底 (40,40,40)；其余 EDGE 1px+PANEL；图标自绘近似；无 1–28 数字/Control Panel(host) 标题）。
- `CAPTION_PANEL`：「K-3 II 控制面板（A 模式）· 按官方手册 印刷 p.12（PDF p.14）A 模式画面近似复刻（宿主绘制 · 24/28 字段；23–26 属 C 模式未画 · 数值为手册示例 · 非固件像素）」。
- `tests/test_ui_realscreen.py`：新增 `test_panel_a_mode_layout_and_ink_guards`（24 项 ink floor、rect 不交/安全框、四外圈 ink 0、#5 高亮、caption A 模式）；旧 caption 断言改成 A 模式；词条/PANEL_ITEMS 28 原文 golden 不动。
- docstring / `run_ui.py --realscreen` help / README §0.5.2 行同步；“4×7 索引格”作为历史。
- `_analysis/m54_refresh_realscreen_previews.py` 标签改 A-mode 并重生成预览：`docs/images/k3ii-realscreen-panel.png` → `e0759a4e8bcd`（19,956 B）；`k3ii-realscreen-four.png` → `37fd5ab41f03`（85,548 B）；status/select/liveview 未变（sha 同旧）。
- 未改：`PANEL_ITEMS` 28 原文、`wrap_label`（保留，旧测试用）、状态机/DISP 三态、Playback、固件/镜像/基线。

## 2. 实测（实现后）

- `render_panel()` 480×320 RGB；确定性；四外圈 ink=0；#5 顶边 (147,64)=TEXT (240,240,240)，#6 顶边 (333,64)=EDGE (92,92,92)。
- 内缩 3px ink 实测：{1:1167, 2:1259, 3:189, 4:558, 5:1355, 6:192, 7:183, 8:175, 9:190, 10:243, 11:237, 12:231, 13:108, 14:211, 15:178, 16:225, 17:121, 18:208, 19:285, 20:279, 21:165, 22:241, 27:1435, 28:78}。
- floors（约 32–39%；floor/actual 31.8–38.5%）：{1:400,2:400,3:70,4:200,5:500,6:70,7:70,8:60,9:70,10:80,11:80,12:80,13:40,14:80,15:60,16:80,17:45,18:70,19:100,20:100,21:60,22:80,27:500,28:30}。
- `tests/test_ui_realscreen.py` → **28 passed**（1.5–1.7 s）；`pytest --collect-only` → **533**（源 def 519）。
- **无字体 fallback**：`WINDIR` 指向无字体目录 → **25 passed, 3 skipped**（wrap 100px / A 版式 / m70 26 ink 三项均未验证；m73 起在 A test 与 status ink 测试补 `pytest.skip`，m70 27 条时点值为 26 passed,1 skipped）。
- **S-1 复核后加固**：加 `PANEL_A_RECTS_GOLDEN`（独立第二份 24 rect golden）、`_text` 捕获值文字 golden（ISO AUTO Setting/100-3200/HDR/ISONR/AF.S/JPEG/SR/date 等；拒 200-6400/AF.C/RAW）、整图 PNG sha `e0759a4e8bcd` golden。**未做**：31 处文字 bbox 适框断言、逐字段归属 golden → 本 test 仍是「24 项区域 ink+几何+值文字」而非语义证明；见 `review_v20_m73.md` S-1。
- **A7 首检（05:00–05:04，48069b4）**：pytest **533 passed, 1 warning in 341.43 s**（342.0 s）；verify_all 19.3 / verify_lv 10.3 / consistency 0.6 → **四项 372.2 s**；AV 148；exit 0；`verify_evening` 16 OK；selfcheck 4 源 OK；demo exit 0。日志 `_analysis/m73_gate_full_533.txt`。
- **复核整改后终检（05:35–05:39，95d59f0）**：pytest **533 passed, 1 warning in 360.29 s**（360.9 s）；verify_all 19.2 / verify_lv 10.8 / consistency 0.6 → **四项 391.4 s**；AV 148；exit 0。**e66 3/3**（533 passed×3；mean 345.18；AV 148/run；source_dirty_runs []）。日志 `_analysis/m73_gate_full_533_final2.txt`、`_analysis/soak/e66/soak_result.json`。

## 3. 读图不确定 / 边界（照设计 §5，不藏）

- A 屏 **24/28**：23–26 属 C 模式（Exposure Setting/Recording Sound Level/Playback Sound Volume/Framerate）不画；**不能称 28/28**。
- 30–40px 扫描→8× 放大仍是近似：图标多为剪影（#7/#8/#10/#12/#14/#15/#21/#22 等）；#17 只是靶框；#20 的 L+3 星（星=质量）是推断；#21 手形用 SR 文字近似；**#28 A 图不可辨，借 C 图箭头作推断占位**；#3 ▶ 语义未知；#2 “Adjustment Range” 等文本为页图 OCR 级。
- 坐标是为 480×320 重排，不是页图像素直译；#5 高亮是值行（ISO AUTO Setting / 100-3200），不是 #1 文本行。
- Live View 面板与 C 模式面板未做；原 4×7 字段索引格已不存在（旧图/旧 sha 只属历史：panel 1b3f115698f8/21924 B、four 15e94501457e/87649 B）。

## 4. 时问 / 后续

- 04:54 开始；timebox：若 S1/S2 不成，回滚到上一绿 commit 7151053，保留设计报告；不半成品提交。
