# PENTAX K-3 II 固件模拟器 · 自主推进计划 v19.0（2026-12-17 晚场）

> 触发：新 goal「继续持续自主推进项目」（2026-12-17 18:36 本机 `Get-Date` 收到；无固定截止时刻）。
> 基线：HEAD `92c0470`（工作树干净）；**518 tests**；18:37 `sandbox_gate.py --fast` **46.1 s 四绿**（verify_all 29.0 / verify_lv 15.5 / consistency 1.6）；python 0。
> 上一轮：v18.0 收口（[收口 v18.0](PENTAX-K3II-收口-v18.0-2026-12-17.md) / [当前入口 12-17](PENTAX-K3II-当前入口-2026-12-17.md)）：四屏路线 A（Status / Control Panel 索引格 / selection / Live View 占位+HUD）、LIVE 宿主演示键、实点、m56 审查修正、soak e60/e61、clean-clone。
> 推进记录：[自主推进-v19.0](PENTAX-K3II-自主推进-v19.0-2026-12-17.md)。
> 原则：不重开已结案逆向（0x91/0x21、DISP↔INFO、P0/排版/图标/触发/推帧/采样/消费/设备中断等）；路线 A 仍是**宿主 PIL 近似示意**（手册原文/示例值；非固件像素、非真机截图）；每切片：代码+测试+报告+门禁+提交（时间用本机 `Get-Date`）；数字实测。

---

## 1. 方向（开放主线 = 真机显示路线 A 继续补全）

| 序 | 切片 | 内容 | 价值/风险 | 状态 |
|---|---|---|---|---|
| 1 | **m59 Status 图标补齐** | 按手册 印刷 p.10（PDF p.12）编号图，补 #3（顶栏第三图标）、#21（右簇上）、#24（右簇右）的最小可辨近似图形；顺带评估 #11 EV 补偿（± 符号加框/数值）、#14 SPOT 与 #23 AF 框位置对调；更新 `STATUS_LIST_ONLY` 诚实清单与测试（目标 25–26/26 呈现、0–1 项只列名） | 小改、可目视、补掉 m55 审查遗留的 3 项缺口 | **✅ 完成（m59）**：26/26、`STATUS_LIST_ONLY=()`、#11 方框、pixel guard、519；fast 32.2 s 四绿（`m59_status_icons.md`） |
| 2 | **m60 Playback 入口 + selection + Histogram** | 新第五屏组：宿主演示键 `PLAY`（与 LIVE 并列；明确非真机按键）进入 Playback；先做 Playback Info Display selection（5 项原文/浮层近似）与 Histogram Display（14 字段；亮度直方图 + RGB 三直方图切换示意）；回放画面为**占位**（非已拍图像）；`DISP/KEY8F` 在 playback 内的行为按手册（切信息类型）设计；退出回原页 | 路线 A 从「拍摄前/中」扩到回放显示，手册 p.16–17 有图有原文；难度中 | **✅ 完成（m60）**：11 键条 + PLAY 宿主演示键 + 5 项 selection 浮层 + Histogram Brightness/RGB + Standard/None + Detailed stub；测试 519→**525**；回放画面占位；`m60_playback.md` |
| 3 | **m61 Playback Detailed Still 46 项** | 手册 印刷 p.14–15（PDF p.16–17）Detailed 版式近似：Still 第 1 页 1–38（38 项）+ Page 2 43–50（8 项）= 46 项；`DETAILED_ITEMS` 50 原文 golden/并集/互斥；4WL/4WR 翻页；stub 换真页；`fields_drawn=46, fields_total=50`；照片占位 | 设计报告 §2.3/§2.4/§5 已有坐标与字段 | **✅ 完成（m61）**：`render_pb_detail(part=1|2)` 真页替换 stub；DETAILED_ITEMS 50 golden；46 项；4WL/4WR 翻页；测试 525→**528**；`m61_detailed_still.md` |
| 4 | **m62 Movies 28 项（并集 50 闭环）** | `render_pb_detail_movie()`：28 字段含 39–42（无 2,10,11,12,18,20,23,27,28,30–34；3 变摄像机、39 10'10"、40/41 录音/声音、42 30p；示例 1/125 F8.0 0.0 FHD Movie 30p 等）；宿主 KEY91 在 Detailed 页切 Still/Movies 示例（或独立入口）；并集 50 测试；文档/收口 | 设计报告 §1.3/§2/§4 已有依据 | **✅ 完成（m62）**：`render_pb_detail_movie()`；KEY91 仅 Detailed 页切 Still/Movies 宿主示例；并集 50 闭环；测试 528→**530**；`m62_detailed_movies.md` |
| 5 | **v19.0 收口 + m63 可选** | **先收口**：全量 530 gate、verify_evening、doc audit、consistency、selfcheck/demo、soak e62（最终代码）、clean-clone、v19.0 收口/入口更新；可选：CUA 实点 PLAY/DISP/4WL/4WR/4WOK/KEY91；Control Panel 手册 A 模式真版式；Live View HUD 位置 | 收口/可选 | **✅ 收口完成（20:03，用户要求收尾）**：全量 529 passed/371.90 s、verify 16 OK、m64 clean-clone 通过、收口 v19.0；**soak e62 在 run1 被中断（0/3，20:02:08；下轮续）**；CUA 实点 Playback 未做（m63 可选） |
| 5 | **门禁与收口** | 每片：聚焦测试 → `--fast`；片组完成：全量 `sandbox_gate.py`（518+）、`verify_evening`、doc audit、consistency、selfcheck、demo；soak（e62+）与 clean-clone；新入口/收口/README 数字同步；独立审查（diff-reviewer） | 质量门 | 贯穿 |

---

## 2. 切片判据（完成定义）

### m59（Status 图标补齐）
- 代码：`k3ii/ui/realscreen.py` 的 `render_status` 增加 #3/#21/#24 的近似图形（按设计坐标；不破坏现有 23 项）；按设计决定 #11/#14/#23 处理。
- 诚实清单：`STATUS_LIST_ONLY` 缩为实际未画项（预期 ≤1；若某图标无法辨认可保留）；注释/docstring/README/入口同步。
- 测试：覆盖清单断言按新数量更新；渲染快照尺寸/像素检查（如有 pixel guard 则加）；聚焦 tests → 全量 518+ → 门禁。
- 文档/报告：`_analysis/m59_status_icons_design.md`（调研）、`_analysis/m59_status_icons.md`（实施+实测+边界）；README §0.5.2 数字同步。

### m60（Playback 轻量屏组）
- 入口：`--realscreen` 键条加 **PLAY** 宿主演示键（第二行 LIVE 旁；注明非真机按键；不加入 `MATRIX_KEYS` 除非有固件依据——待设计）；`PLAY` 从 status/panel/select/liveview 进入 playback；再按回原页；`DISP` 在 playback 内按设计（如切换信息类型）。
- 屏：Playback Info Display selection（5 选项原文；浮层近似）与 Histogram Display（14 字段；亮度/RGB 直方图示意、示例值、占位回放画面）。
- 诚实边界：回放画面是 placeholder（非拍摄/非真机图像）；PLAY 是宿主演示键；字段原文来自手册；不是固件像素；不假装真回放。
- 测试：新增测试（字段 golden、状态机进出/回原页、PLAY 不改变 --camera 绑定、render 尺寸等）；总数同步（518 → 新值）；`--fast` → 全量 → 文档。

### m61（拉伸）
- Detailed Information Display 50 字段版式近似；若工作量过大可先做「50 字段原文 golden + 简化两栏/分区块 + 未画清单」，在报告中如实标注近似程度。

---

## 3. 协同与资料

- 只读设计调研：`status-icon-analyst` → `_analysis/m59_status_icons_design.md`；`playback-designer` → `_analysis/m59_playback_design.md`。
- 复用资料：`_analysis/refs/k-3-2.txt`、`pages/p10..p21.png`、m47 裁剪；手工放大裁剪存 `_analysis/refs/m59_*`（gitignored）。
- 独立复核（切片后）：diff-reviewer 只读审查报告/代码/文档一致性；table-verifier 式 golden 复核按需。
- 版本/提交：每切片单独提交，提交消息含本机时刻；入口 2026-12-17 或新入口/收口在片组收尾时更新。

## 4. 变更记录

| 时刻（本机） | 版本 | 变化 |
|---|---|---|
| 2026-12-17 18:36–18:4x | v19.0 计划 | 新 goal 启动；基线 92c0470/518/clean/fast 46.1 s；确定 m59 Status 补图 → m60 Playback 轻量屏组 → m61 Detailed(拉伸) → m62 可选；两路只读设计调研启动 |
| 2026-12-17 18:55–19:01 | v19.0 m59 | Status 图标补齐：补 #3/#21/#24 + #11 方框 → 26/26、`STATUS_LIST_ONLY=()`、pixel guard；测试 518→519；fast 32.2 s 四绿；见 `m59_status_icons.md` |
| 2026-12-17 19:04–19:2x | v19.0 m60 | Playback 组：11 键条（+PLAY/4WL/4WR/4WOK）+ 5 项 selection 浮层 + Histogram Brightness/RGB + Standard/None + Detailed stub；回放画面占位；测试 519→525；见 `m60_playback.md` |
| 2026-12-17 19:22–19:3x | v19.0 m61 | Detailed Still 两页（1–38 + 43–50 = 46 项）替换 stub；DETAILED_ITEMS 50 原文 golden/并集；4WL/4WR 翻页；测试 525→528；见 `m61_detailed_still.md` |
| 2026-12-17 19:40–19:5x | v19.0 m62 | Detailed Movies 28 项（含 39–42）；KEY91 仅 Detailed 页切 Still/Movies 宿主示例；并集 50 闭环；测试 528→530；见 `m62_detailed_movies.md` |
| 2026-12-17 20:01–20:03 | v19.0 收尾 | 用户要求对当前步骤收尾；soak e62 于 20:02:08 中断（run1，0/3，存档 refs）；m64 clean-clone 通过；收口 v19.0 + 入口/README/记录定稿；提交 |
