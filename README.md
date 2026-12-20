# PENTAX 相机固件模拟器 · 工作区

> 本目录 = 本项目今后唯一的工作区。
>
> **最终验收总览**：[PENTAX-K3II-最终验收-v24-v33-2026-12-19.md](docs/PENTAX-K3II-最终验收-v24-v33-2026-12-19.md)（v24–v33 十段 + v34 Menu 增补：功能/提交/测试/gate/clean-clone/复核/边界一页查）。
>
> **最新（v35.0.0，2026-12-20 更新；Phase A/B/C1/C2/C3/C4/D 收口，未发布）**：**宿主演示菜单 P2：手册 Menu List 印刷 p.20–26（PDF p.22–28）5 类 14 页签只读目录** —— `hostmenu.py` 扩为 A1–A4（Rec. Mode）/ B1（Playback）/ C1（Movie）/ D1–D4（Set-up）/ E1–E4（Custom Setting）；**91 顶层行 + 60 组内行**（m106 对照 PDF 渲染页核对：A1 `HDR Capture` 组 3、A2 Lens/D-Range/GPS、A3 Live View 6 含 Composition Adjust. / Electronic Level 2、A4 E-Dial Programming 12 曝光模式行+Rotation Direction 13 行 / Instant Review 6 / Digital Preview 4 / Button Customization 3、D1 LCD Display 3、D2 File No. 2、B1 Slideshow 4）。根页 **4WL/4WR 切 14 页签（跨类别循环）**、4WU/4WD 选行、4WOK 进可调 Image Capture Settings 子菜单（仍仅 3 HostParams + PEF 示例）或只读组子页/提示；**Playback 内 MENU 也进菜单（B1 起，退出回原回放页/原 movie caption）**。**全为宿主 PIL 绘制/手册默认值或示例；非真机菜单树/非实时相机设置/非固件像素；不改固件/镜像/检查点/引擎；旧 status/panel/select/liveview/Playback 像素不变**。测试 **684 项**全绿（Phase B 648 + C1 10 + C2 15 + C4 5 + D 6；源 def 670；22 UI focused 181 passed；Phase B 最终 gate HEAD `c639601`：648 passed/385.76s/四项 419.0s/AV149/exit 0/clean-clone 全过/reviewer-v35-b 0 Blocker/0 新 Major；**Phase C1 已完成（修订后）**：viewport.py + `run_ui.py --ui-info [--sim-workarea WxH]` 只读诊断；reviewer 修复 chrome 宽16(1066×1349)/惰性包初始化不加载 unicorn/Tk/PIL/clamp/严格校验/空 sim/来源字段；最终 gate HEAD b28ad24 **658 passed/438.28s/四项476.0s/AV149/exit0**；clean-clone 全过；**Phase C2 已完成**：work-area fit/compact 纵向+横向滚动宿主/`--ui-scale` Tk scaling/面板 tile_right 2D 打包/保存位置 clamp；真实 full(1036×1325+三面板 bounds 全在 2560×1392 内) 与 compact 125%(1036×704@1366×728) CUA 截图；初轮 gate HEAD `95cbde6` 670 passed/435.67s 为历史；修订后 HEAD `94b282e` gate **673 passed/351.74s/四项383.5s/AV149/exit0**，clean-clone collect673/focused181/fast34.1s/demo11.8s 全过；C3 CUA 真实输入被 Windows FOREGROUND_DENIED 拒绝（负结果 m112）；C4 工具/便携/soak 下续）；报告 `_analysis/m108_v35_menu_p2.md`、数据提取 `_analysis/m106_manual_menu_p2_extract.md`；先读 [入口 v35.0](docs/PENTAX-K3II-当前入口-v35.0-2026-12-20.md)、[收口 v35.0](docs/PENTAX-K3II-收口-v35.0-2026-12-20.md)。
>
> **上一轮（v34.1，2026-12-19 15:xx 更新）**：**修复用户实测两条：窗口宽度自动抖动 + 进菜单后卡死** —— ① Tk 根窗跟着 status/caption/help 文案 reqwidth 在 794↔1036（菜单 caption 又到 1001）来回、auto_arrange 三面板跟着跳；realscreen 显式锁 `main_size=(1034,1293)`（CUA 外框 **1036×1325**，24 次轮询同 bounds、四窗无叠）。② `--auto` 的 `session.run(100000)` 撞 `UC_ERR_INSN_INVALID` 后 `Session._run_worker` 逐条重试补 target 卡住 UI worker 数分钟，4WD/4WR/4WOK 全排队 → 菜单死；`_run_worker` 遇 `error/stop_reason=uc-error` 立即 break，`_auto_step` 停自动刷新并状态栏提示，宿主菜单/按键继续可用（修复后快速序列 4WD/4WR 14M→4WOK→MENU→status 14M；无点击 auto run 5.91→5.92）。collect **633**（631+2，test_ui_session +2；源 def 619）；19 UI focused 141 passed；+session 158 passed；无字体 153+5（以门禁为准）。详见 [修复 v34.1](docs/PENTAX-K3II-修复-v34.1-2026-12-19.md)、`_analysis/m104_v34_1_width_freeze.md`、收口 v34.0 续节；全量 gate/clean-clone 下续。
>
> **上一轮（v34.0，2026-12-19 14:1x 更新）**：**v34.0 realscreen MENU 按键修复：宿主演示菜单 P1** —— 旧 `--realscreen` 的 MENU（KEY90/机身 `back.menu`）只是无动作的固件直读键；新增 `hostmenu.py` + `render_menu` 宿主菜单页（手册 印刷 p.19 / PDF p.21 顶部 6 项示例 + `Image Capture Settings` 4 项：File Format / JPEG Recorded Pixels / JPEG Quality 接 HostParams、RAW File Format=PEF 示例）。MENU 在 status/panel/select/liveview 进/出菜单（回原页、保留 panel 变体 caption）；**4WU/4WD 上下选、4WOK 进子菜单/确认、4WL/4WR 子菜单改值、MENU 取消/退出**；键条 11→**13 键 2 行（7+6）**；Playback 内 MENU/页签切换/完整菜单表留 P2。**全为宿主 PIL 绘制/示例条目/非真机菜单树/非固件像素；不写固件/镜像/检查点/引擎**。隐藏 Tk 点击 smoke + CUA 3 截图（13 键状态、菜单根页、子菜单 14M）；tests **631**（620+11：hostmenu 5 + realscreen_menu 6；源 def 617）；focused **141 passed**；无字体 **136 passed, 5 skipped**（以门禁为准）。先读 [入口 v34.0](docs/PENTAX-K3II-当前入口-v34.0-2026-12-19.md)、[收口 v34.0](docs/PENTAX-K3II-收口-v34.0-2026-12-19.md)；报告 `_analysis/m102_v34_menu.md`、截图 `docs/images/k3ii-v34-*.png`。
>
> **上一轮（v33.0，2026-12-19 05:58）**：**v33.0 forest 第 5 套宿主 UI 配色 + 机身窗标题随面 + reviewer-v30 addendum 细节（GFX 对标窗口显示第十段）** —— `--ui-theme forest` / F9 循环 origin→daylight→nordic→midnight→**forest**→origin（23 token 森绿暗色，仅宿主 Tk）；机身窗标题随面（all `…三面` 保持 v24 原文；单面 `…正面/背面/顶面`；`body_window_title`/`BODY_FACE_TITLES`）；addendum 2 Minor 修：无 `--prefs-file` 时『记住窗口位置』文案改『仅本次会话…未配置 --prefs-file 或写入失败，重启不恢复』，记住时 merge 保留不可见旧位置；补 Float/Body auto 门控单测。隐藏 smoke `v33_theme_title_smoke.py` + 真窗 CUA forest 截图（main 1036×1240、body 526×312 标题含背面）。tests **620**（619 +1 gating；源 def 606）；focused **130 passed**；无字体 **125 passed, 5 skipped**。先读 [当前入口 v33.0](docs/PENTAX-K3II-当前入口-v33.0-2026-12-19.md)、[收口 v33.0](docs/PENTAX-K3II-收口-v33.0-2026-12-19.md)、[记录 v24.0](docs/PENTAX-K3II-自主推进-v24.0-2026-12-19.md)；报告 `_analysis/m100_v33_forest_title.md`、截图 `docs/images/k3ii-v33-forest-*.png`。
>
> **上一轮（v32.0，2026-12-19 05:44）**：记住窗口位置（`记住窗口位置` 按钮→prefs `positions`；auto 关重启/重开恢复；587×658）；reviewer-v30 1 Major+4 Minor 修复（after350/delayed/debounced 门控；Float/Body；`--no-auto-arrange` 显式优先 prefs；关机身窗 F11 存储；show 失败回滚）；全量 **619 passed / 345.73 s；四项 377.0 s；AV 148**；focused 129；无字体 124+5；[v32 收口](docs/PENTAX-K3II-收口-v32.0-2026-12-19.md) / [v32 入口](docs/PENTAX-K3II-当前入口-v32.0-2026-12-19.md) / `_analysis/m99_v32_positions_reviewfix.md` / `_analysis/m99_review_v32_addendum.md`。
>
> **更早（v31.0，2026-12-19 05:30）**：Control Panel #20 JPEG 像素/品质联动（jpeg_pixels→A/LV 文本 14M/6M/2M；jpeg_quality→BETTER/GOOD 替星；默认 L+3星；C 忽略）；3 张 PNG；全量 **613 passed / 368.68 s；四项 400.6 s；AV 148**；focused 123；无字体 118+5；[v31 收口](docs/PENTAX-K3II-收口-v31.0-2026-12-19.md) / [v31 入口](docs/PENTAX-K3II-当前入口-v31.0-2026-12-19.md) / `_analysis/m98_v31_panel_jpeg20.md`。
>
> **更早（v30.0，2026-12-19 05:17）**：`auto_arrange` 自动整理开关（prefs 默认 true/--no-auto-arrange/控制窗 auto_btn/toggle）+ 全部开/关 open_all/close_all（all_btn 动态 收起全部↔打开全部）；控制窗 498×658 新按钮完整；四窗 origin CUA 无叠 + 截图；全量 **611 passed / 412.06 s；四项 449.0 s；AV 148**；focused 121；无字体 116+5；[v30 收口](docs/PENTAX-K3II-收口-v30.0-2026-12-19.md) / [v30 入口](docs/PENTAX-K3II-当前入口-v30.0-2026-12-19.md) / `_analysis/m97_v30_window_actions.md`。
>
> **更早（v29.0，2026-12-19 05:02）**：机身窗单面视图（all/front/back/top；360/420×210 同高；F11/--body-face/prefs body_face；背屏仅背面、肩屏仅顶面、正面无镜像）；隐藏 smoke + 4 张 CUA 截图；全量 **607 passed / 404.25 s；四项 440.1 s；AV 148**；focused 117；无字体 112+5；[v29 收口](docs/PENTAX-K3II-收口-v29.0-2026-12-19.md) / [v29 入口](docs/PENTAX-K3II-当前入口-v29.0-2026-12-19.md) / `_analysis/m96_v29_body_faces.md`。
>
> **更早（v28.0，2026-12-19 04:44）**：`--prefs-file` 宿主窗口偏好 JSON（ui_theme/body_theme/三面板 open/float Pin+scale）读写/恢复，隐藏 smoke 保存→重启恢复 daylight+studio+三面板+Pin+2×/960×640，真窗只传 prefs 恢复四窗 CUA 无叠 + 3 截图；`ui_prefs.py` 校验/坏文件回退/`.tmp`+os.replace 原子；全量 **603 passed / 410.33 s；四项 447.0 s；AV 148**；focused 113；无字体 108+5；[v28 收口](docs/PENTAX-K3II-收口-v28.0-2026-12-19.md) / [v28 入口](docs/PENTAX-K3II-当前入口-v28.0-2026-12-19.md) / `_analysis/m94_m95_v28_ui_prefs.md`。
>
> **更早（v27.0，2026-12-19 04:29）**：Control Panel 宿主联动（changed-only：A #16 focus/#19 format/#9 HDR、LV #19/#9、C #23 exposure_mode+#2 模式全名/#9 HDR；caption 宿主改值格说明；`info panel_host_overrides/fields`；默认 hash/金标不变）+ 4 张动态 PNG；全量 **596 passed / 410.37 s；四项 447.3 s；AV 148**；focused 106；无字体 101+5；[v27 收口](docs/PENTAX-K3II-收口-v27.0-2026-12-19.md) / [v27 入口](docs/PENTAX-K3II-当前入口-v27.0-2026-12-19.md) / `_analysis/m93_v27_panel_hostsync.md`。
>
> **更早（v26.0，2026-12-19 04:14）**：4 套宿主 UI 配色（origin/daylight/nordic/midnight；`--ui-theme`/F9/控制窗按钮；只换宿主 Tk 树/Canvas/ttk，PIL 示意屏/body 画布不变）+ 整理窗口（工具栏/控制窗/F10）+ 自适应 gap→≥3/margin→≥2 + compact_hint；主窗 1036×1240、三主题四窗 CUA 无叠 + 8 张截图；全量 **593 passed / 521.78 s；四项 558.5 s；AV 148**；focused 103；无字体 98+5；[v26 收口](docs/PENTAX-K3II-收口-v26.0-2026-12-19.md) / [v26 入口](docs/PENTAX-K3II-当前入口-v26.0-2026-12-19.md) / `_analysis/m90_m92_v26_ui_theme.md`。
>
> **更早（v25.0，2026-12-19 03:43）**：控制窗（8 模式拨盘/对焦 3 按钮/快捷操作/摘要/快捷键提示）+ 9 项宿主快捷键（F5–F8/[ ]/, ./Ctrl+R）+ 参数直设 API + 排布实测修正（size_hint req+2×32, gap8 margin4）；全量 585 passed / 554.04 s（干净重跑）/四项 604.1 s/AV 148；focused 95；无字体 90+5；[v25 收口](docs/PENTAX-K3II-收口-v25.0-2026-12-19.md) / [v25 入口](docs/PENTAX-K3II-当前入口-v25.0-2026-12-19.md) / `_analysis/m87_m89_v25_controls_shortcuts.md`。
>
> **更早（v24.0，2026-12-19 03:13）**：WindowLayout + 浮动屏幕镜像窗（1×/2×/Pin/抓帧/重开）+ 机身窗（三面矢量/dark·studio/屏·EVF·肩屏宿主镜像/3 键映射）；全量 **572 passed / 386.54 s；四项 421.3 s；AV 148**；focused 82；无字体子集 36；[v24 收口](docs/PENTAX-K3II-收口-v24.0-2026-12-19.md) / [v24 入口](docs/PENTAX-K3II-当前入口-v24.0-2026-12-19.md) / `_analysis/m84_m86_window_display.md`。
>
> **更早（v23.0，2026-12-19 02:43）**：独立虚拟前/后拨轮 + 16 项/5 组宿主参数 + E-Dial 默认表（宿主简化）；全量 **554 passed, 0 skipped / 384.70 s；四项 417.4 s；AV 148**；focused 49，无字体 44+5；collect 554（源 def 540）；复核 `reviewer-v23` 无 Blocker、M1/m1/m2/m3 已修并回归；[v23 收口](docs/PENTAX-K3II-收口-v23.0-2026-12-19.md) / [v23 入口](docs/PENTAX-K3II-当前入口-v23.0-2026-12-19.md)。
>
> **更早（v22.0，2026-12-18 20:40）**：窗口新增常驻按键说明（当前页/Control Panel 变体上下文 + 11 键 + 不可点提示）与四参数调节台（快门/光圈/ISO/曝光补偿；−/+ 或滚轮；只重画示意值）；全量 541 passed / 405.41 s、四项 440.8 s、AV 148；focused 36、无字体 31+5；[v22 入口](docs/PENTAX-K3II-当前入口-v22.0-2026-12-18.md) / [v22 收口](docs/PENTAX-K3II-收口-v22.0-2026-12-18.md)。
>
> **再上一轮（v21.0）**：[v21 收口](docs/PENTAX-K3II-收口-v21.0-2026-12-18.md)。
>
> **上一轮（v19.0，2026-12-17 20:03）**：先读 [当前入口-2026-12-17](docs/PENTAX-K3II-当前入口-2026-12-17.md) 与 **[收口 v19.0](docs/PENTAX-K3II-收口-v19.0-2026-12-17.md)**（晚场：m59 Status 26/26 → m60 Playback 组 → m61 Detailed Still 46 → m62 Movies 28/并集 50；**530 tests**；全量 529 passed,1 skipped/371.90 s；verify 16 OK；clean-clone 通过；soak e62 用户收尾时中断待续）；早场 [收口 v18.0](docs/PENTAX-K3II-收口-v18.0-2026-12-17.md)；上一版 [当前入口-2026-12-16](docs/PENTAX-K3II-当前入口-2026-12-16.md) / [收口 v17.1](docs/PENTAX-K3II-收口-v17.1-2026-12-16.md)
> （**12-16 凌晨场**：E56 = E55-5/E55-6 落地；E57 可选加固；m43 回读；测试 490→500；e57/e58/e59 soak 各 3/3；**02:33–05:26 中断 2h53m** 入账）。
> **审计入口**：[PENTAX-K3II-审计文档-2026-12-17](docs/PENTAX-K3II-审计文档-2026-12-17.md)（自报；12-17 23:38 快照）→ [独立审计报告-2026-12-18](docs/PENTAX-K3II-独立审计报告-2026-12-18.md)（发现 M1 等）→ [对照复核-2026-12-18](docs/PENTAX-K3II-独立审计报告-对照复核-2026-12-18.md)（lead 复核裁定）→ **[自主长程计划 v20.0（2026-12-18）](docs/PENTAX-K3II-自主长程计划-v20.0-2026-12-18.md)** → **[收口 v20.0](docs/PENTAX-K3II-收口-v20.0-2026-12-18.md)** / [当前入口-2026-12-18](docs/PENTAX-K3II-当前入口-2026-12-18.md)（审计整改主项 04:30 完成；T0=03:14:10；记录 [自主推进-v20.0](docs/PENTAX-K3II-自主推进-v20.0-2026-12-18.md)）。
> **12-16 傍晚场**：m44 按键正名（S1=SWS / S2=SWR / AF / KEY8F=DISP / KEY90=MENU / KEY91=0x21 未命名）；m45 `--realscreen` 手册版式状态屏（宿主绘制）；见 [m44](_analysis/m44_keys_real_display.md) / [m45](_analysis/m45_realscreen_and_clicks.md)。
> **12-16 晚场（新对话接手，m46）**：先补齐全量 500 干净 summary（**499 passed, 1 skipped in 388.13s**；`check_all` 四项全通过 421.5s；本会话 workspace-write 沙箱需工作区 TEMP + sitecustomize 垫片，见 [m46 报告 §1](_analysis/m46_matrix_menu_keys.md)）；m46 把 `--camera/--fwmenu` 菜单旧绑定（KEY90 上/KEY91 下/S1 进/S2 返）删掉，改 **4WU 上 / 4WD 下 / 4WOK 确认 / MENU 返回上级**（固件名 + 手册 PDF p.11；接宿主演示菜单仍是推断）；按键条第二行加 5 个矩阵导航键；直读键只走已接通快路径（S1→mode 3、KEY91→mode 2），其余不假折叠；测试 **620 项**（m46 后 510；m48 后 512；m49 后 513；m50 后 516；m52 后 517；m53 后 518；v19 m59 后 519；m60 后 525；m61 后 528；m62 后 530；v20 m65 后 532；m73 后 533；v21 m76 后 536；v22 m77 后 541；v23 后 554；v24 后 572；v25 后 585；v26 后 593；v27 后 596；v28 后 603；v29 后 607；v30 后 611；v31 后 613；v32 后 619；**v33 后 620**）；实点：10 遗留键 + 4WD + DISP 三态 + LIVE 通过（m51；LIVE 首击异常已记）；全量 510 已绿；全量 518 绿（m55 后 365.73 s @03:36:37；m56 后 364.82 s / check_all 396.9 s @04:13:33）；v19 m60 后全量 525 绿（524 passed, 1 skipped / 367.32 s；check_all 399.7 s @19:20:40）；**m61 后全量 528 绿（527 passed, 1 skipped / 366.96 s；check_all 399.4 s @19:39:11）；m62 后全量 530 绿（529 passed, 1 skipped / 371.90 s；check_all 404.8 s @19:53:22）；verify_evening 16 OK / 0 FAIL @19:55:38**。见 [m46](_analysis/m46_matrix_menu_keys.md)、[m47 按键名探针](_analysis/m47_key_unknown_probe.md)、[m47 路线 A 审计](_analysis/m47_routea_manual_next.md)。
> **12-17 晚场（v19.0 启动 → 20:03 收尾）**：新 goal「继续持续自主推进项目」（18:36 本机）；基线 `92c0470` / 518 tests / clean / `--fast` 46.1 s 四绿；计划 [自主推进计划 v19.0（2026-12-17 晚）](docs/PENTAX-K3II-自主推进计划-v19.0-2026-12-17.md)：m59 Status 图标补齐 → m60 Playback 轻量屏组（PLAY 宿主演示键 + selection + Histogram）→ m61 Detailed 50 字段（拉伸）→ m62 可选；不重开已结案逆向；路线 A 仍是宿主近似示意。**m59 已做**：Status 补 #3/#21/#24 + #11 方框 → 26/26、`STATUS_LIST_ONLY=()`；测试 518→**519**；见 [m59 报告](_analysis/m59_status_icons.md)。**m60 已做**：Playback 组（键条 11 键 + PLAY 宿主演示键 + 5 项 selection 浮层 + Histogram Brightness/RGB + Standard/None + Detailed stub；回放画面为占位）；测试 519→**525**；见 [m60 报告](_analysis/m60_playback.md)。**m61 已做**：Detailed Information Display · Still 两页（第 1 页 1–38 + Page 2 43–50 = **46 项**；`DETAILED_ITEMS` 50 原文 golden；4WL/4WR 翻页；`fields_drawn=46, fields_total=50`，Movies 28 项仍 m62）；测试 525→**528**；见 [m61 报告](_analysis/m61_detailed_still.md)。**m62 已做**（v19.0 收尾：m59–m62 全部完成，530 tests；soak e62 用户收尾时中断 0/3 待续；见 [收口 v19.0](docs/PENTAX-K3II-收口-v19.0-2026-12-17.md)）：Detailed Movies 28 项（含 39–42；摄像机/10'10"/1/125 F8.0 SR/麦克风 AUTO L R/ISO 1600 ±0.0/5000K WB G1A1 55.0mm/Movie FHD 30p 两个 AUTO/date；无 2,10,11,12,18,20,23,27,28,30–34）；`render_pb_detail_movie()`；**KEY91 仅 Detailed 页切 Still↔Movies（宿主示例；真机按媒体自动）**；并集 50 闭环；测试 528→**530**；见 [m62 报告](_analysis/m62_detailed_movies.md)。推进记录：[自主推进-v19.0](docs/PENTAX-K3II-自主推进-v19.0-2026-12-17.md)。
> **上一轮长程计划**：[自主长程计划 v18.0（2026-12-17）](docs/PENTAX-K3II-自主长程计划-v18.0-2026-12-17.md)（**已执行并收口**：T0 02:49:57 → 07:30；推进记录 [自主推进-2026-12-17](docs/PENTAX-K3II-自主推进-2026-12-17.md)；[收口 v18.0](docs/PENTAX-K3II-收口-v18.0-2026-12-17.md)）。
> **12-17 凌晨场（v18.0 执行）**：G1 达成——垫片入库 + 全量 **510 → 509 passed, 1 skipped / 378.69 s**；`check_all` 四项全通过 418.5 s；`verify_evening` 9 段 16 项全 OK；见 [m48_gate_env](_analysis/m48_gate_env.md)。**m48**：路线 A 数据/文案更正——`PANEL_ITEMS` 换手册 印刷 p.12（PDF p.14）28 项原文、`STATUS_ITEMS` #3/#26 补全、caption 页码双标、Control Panel 改称宿主字段索引格（非手册版面）、删右下重复电池；测试 510→**512**（golden 全等）；见 [m48 报告](_analysis/m48_routea_corrections.md)。**m49**：第三屏 Shooting Info Display selection（取景器 4 选项原文；DISP/KEY8F 三态循环 status→panel→select→status；仅显示，不做 C/D/E 选择）；测试 512→**513**；见 [m49 报告](_analysis/m49_info_select_screen.md)。**m50**：Live View 页（26 字段原文 + 手册示例 HUD；**Live 画面是占位示意**；`--realscreen` 键条加 LIVE 宿主演示键（不是手册 K 键）进入/退出，回原页）；测试 513→**516**；见 [m50 报告](_analysis/m50_liveview_screen.md)。**m51**：真鼠标实点复核——`--camera` 10 个遗留键全过（4WD 复验；4WU 上移/4WD 4 连/4WL/4WR 无动作/4WOK 进 `.. > Text Size` 子页/MENU 返回根页保留选中/S1/S2/DISP/AF/KEY91/根页 MENU 不改页）；`--realscreen` DISP 三态闭环 + LIVE 进出回原页（LIVE 首击一次未生效已如实记；后 4 次成功）；见 [m51 证据](_analysis/m51_click_evidence.md)。**m52 打磨**：Control Panel 索引格改用 `wrap_label` 折行（28 项字段名完整显示，不再截短/`--`）；测试 516→**517**、`--fast` 31.7 s 四绿；见 [m52 报告](_analysis/m52_panel_wrap.md)。**m53**：Status 按手册 印刷 p.10（PDF p.12）图修（顶栏 Wi-Fi→GPS/LOG→SR ON→电池、ISO 行弧线、EV 标签无 0、#19 ± 图标、卡图标、`STATUS_LIST_ONLY` 3 项只列名/23 项有近似呈现（#2 星标、#26 卡+2000、#11 EV 框 ± 按编号图；m56 更正））；测试 517→**518**；见 [m53 报告](_analysis/m53_status_polish.md)。**m54**：`docs/images` 路线 A 四屏预览重生成（`k3ii-realscreen-{status,panel,select,liveview,four}.png`，对应 m48–m53 最新渲染）；README 新增 §0.5.2。见 [m54 报告](_analysis/m54_previews_and_readme.md)。**m55**：`--realscreen --screenshot` 真窗口截图 `docs/images/k3ii-realscreen-window.png`（798×540）。**m56（独立审查修正）**：更正 `STATUS_LIST_ONLY` 3 项/23 项、m51 计数（camera 15 次点击；LIVE 首击异常+4 次成功）、`wrap_label` 字体回退像素守护、Live View 竖线右移不穿 +1.7EV、selfcheck 4 源措辞、m44 §4.1 过时表追注；soak **e60 3/3**（518×3；mean 363.55 s）、**e61 3/3**（最终代码 1fe9a75；518×3；mean 350.95 s）；clean-clone（`git archive` + 2 个 ignored 资产）selfcheck 4 源 OK / `--fast` 30.6 s 四绿；报告 [m56](_analysis/m56_review_fixes.md)、[审查](_analysis/m55_v18_review.md)、[m58](_analysis/m58_clean_clone.md)。
> 12-15 的 [收口 v17.0](docs/PENTAX-K3II-收口-v17.0-2026-12-15.md) / [当前入口-2026-12-15](docs/PENTAX-K3II-当前入口-2026-12-15.md) 仍可读（异常终止 13h17m、E54、图集、m42、soak v17.1 10/10）。
> **E54 更正**（[_analysis/m41_report.md](_analysis/m41_report.md)，已落地 `fceb68f`）：**AP=2 是"用户只读/特权读写"不是"仅特权"**；0x3C 取指**只由 XN=1** 挡；
> Unicorn 同时判 AP/XN/domain；「真机两条都阻止」「只看 XN」「清 XN 顺带放松 AP」与**诚实边界第 15 条作废**；固件 DACR 实为 `0x5555FFFF`。
> 计划与判据见 [自主长程计划 v17.0](docs/PENTAX-K3II-自主长程计划-v17.0-2026-12-15.md)。
> 下方 2026-12-14 及更早文字中的旧说法均以 E54 为准（当前向已直接改，历史向已加【E54 更正】块；`_analysis/m41_doc_audit.py` 0 未解释）。
>
> **上一轮（2026-12-14 05:0x 更新）**：先读 [收口 v16.0](docs/PENTAX-K3II-收口-v16.0-2026-12-13.md)
> （§0 一句话 / §7 终值 / §9 复现命令，以及 **§10–§14 的 2026-12-14 补正：E48/E49/E51/E52/E53**），
> 再看 [本轮计划 2026-12-14](docs/PENTAX-K3II-本轮计划-2026-12-14.md)（判据与时间表）与
> [自主推进 §31](docs/PENTAX-K3II-自主推进-2026-12-13.md)（每小时记录）；历史结论看 v13.0 / 12-09。
> 下面 0–3 条是 2026-12-05 的历史接手说明，仍然有效（解释器一条已更正，见第 1 条）。
>
> 0. **要快速接手，先读两份表**：
>    [缺失项总表](docs/PENTAX-K3II-缺失项总表-2026-12-05.md)（已确认正常 W1–W6 / 已确认缺失 E1–E5、S1–S2、D1–D4、C1 / 六条已撤回判断）
>    与 [下一阶段方案 v7.0](docs/PENTAX-K3II-下一阶段方案-v7.0-2026-12-05.md)（三条路线 + 里程碑 M1–M4）。
> 1. **项目解释器 = 系统 Python 3.13**（`C:\Users\16454\AppData\Local\Programs\Python\Python313\python.exe`，3.13.12；
>    unicorn 2.1.4 / pytest 9.0.2 / capstone 5.0.7 都在这个解释器里）。**DSH 运行时 python 3.12 没有 unicorn/pytest，跑不了本项目。**
>    （2026-12-14 03:2x 实测：DSH python `import unicorn` 失败；`py -c pass` 与 python313 各 3 次全部 exit 0 ——
>    旧说明「系统 Python 3.13 已损坏、要用 DSH python」是**反的**，已更正。）
>    $PY = '`C:\Users\16454\AppData\Local\Programs\Python\Python313\python.exe`'
> 2. **一条命令看效果**：`python run_demo.py`（基线启动 + 按键探针 + 能力对照；`--fast` 只跑启动，`--screen` 走旁路出帧，`--bringup` 走「固件自己的 API 上电 -> 上传 -> 出帧」，需检查点）。
> 3. 改任何东西之后跑四项检查（应当全部通过）：
>    & $PY -u _analysis/check_all.py --fast        # 约 30 秒
>    & $PY -m pytest tests -q                     # 测试 **634 项**（m67 起 0 skipped；v21 m76 +3；v22 m77 +5；v23 +13；v24 +18；v25 +13；v26 +8；v27 +3；v28 +7；v29 +4；v30 +4；v31 +2；v32 +6；v33 +1；v34 +11；v34.1 +2；v34.2 +1）
>    & $PY -u _analysis/sandbox_gate.py           # 本会话 workspace-write 沙箱专用等价入口（垫片入库；全量 510 实测 509 passed, 1 skipped / 378.69 s；普通环境仍用 check_all.py）
>
> **当前状态（2026-12-15 更新，最新）**
>
> * **E54 已落地**（`fceb68f`，18 文件 +423/−58）：ARMv7 权限语义更正 —— AP=2=用户只读/特权读写；0x3C **只由 XN=1** 挡；Unicorn 同时判 AP/XN/domain；DACR=0x5555FFFF；边界 15 作废；m31d/m31e 更正。详见 [收口 v17.0](docs/PENTAX-K3II-收口-v17.0-2026-12-15.md) / [当前入口-2026-12-15](docs/PENTAX-K3II-当前入口-2026-12-15.md) / [_analysis/m41_report.md](_analysis/m41_report.md)。
> * **图集已入库**（`2f7f3ac`；41,824 B / 721 条）：干净检出 `ok=True reason=ok entries=721 primed=721`（读盘 5.37 ms，菜单 0.08 s）／无图集回退 `ok=False reason=missing`（菜单 1.74 s）；确定性 10/10；复测根页 **1439.5/1414.2 → 7.3/6.8 ms**、端到端 **2803/2725 → 1350/1342 ms**（n=3×2）；像素 0 差异。详见 [_analysis/atlas/REPORT-2026-12-15.md](_analysis/atlas/REPORT-2026-12-15.md)。
> * **12-16 凌晨场（v17.1）**：**E56** = E55-5/E55-6 落地（pabt 入口 CPSR **0x20000197**；SVC 只置 I；`EXC_TABLE` EXCP 键 5=irq/6=fiq/7=bkpt）；**E57** = `hard_exit_if_thread_alive()` 公共兜底（app.close 与 run_ui 共用）；**m43** 回读（旧 SCTLR **0x00C50078**、pabt handler SPSR **0x20000010**）；测试 **490 项**（489 passed / 1 skipped）；e57/e58/e59 soak 各 **3/3**；累计 **38/38** exit 0；`verify_evening` 9 段 16 项；`check_all --fast` 30.6 s 四绿。
> * **中断事实**：12-15 **03:05 异常终止 13h17m**（07:30 目标未达成）→ 16:23 恢复 → 23:17–00:59 补课（G4 m42 / soak 10/10 / 测试 481）→ **12-16 02:33–05:26 中断 2h53m**（03/04/05 整点未执行）→ 05:26 恢复 → 07:00–07:30 收尾。详见 [收口 v17.1](docs/PENTAX-K3II-收口-v17.1-2026-12-16.md) / [推进记录-2026-12-16](docs/PENTAX-K3II-自主推进-2026-12-16.md) / [收口 v17.0 §10](docs/PENTAX-K3II-收口-v17.0-2026-12-15.md)。
>
> **历史状态（2026-12-13 / 12-14，保留）**
>
> * **背屏菜单改成固件文本库原文**：63 条目录 + **回读校验**（每条地址的镜像字节解码后与键名逐字节比对），
>   5 页（`Parameter Adj.` → Date Format / World Time / Composite Mode / Text Size）。
>   大小写按镜像（是 `Sharpness` 不是 `SHARPNESS`——旧解码规则写错了，字库有独立小写字形）。
> * **状态值来自固件**：固件自己的 tick 字段 `0x403081E0`（写者 `0x0213997C`，每 100,000 条 +1）已接进状态面板与肩屏；
>   按键状态显示固件折叠代码写出的 `byte5`（全松 0xFF）。
> * **帧缓存**：只重画变化的行 ⇒ 换选中项 **1517.6 ms → 478.6 ms（3.17×）**，像素与整页重画逐字节相同。
> * **L2 定性（B1 再收紧一格）**：注册 API `0x02135628` 在镜像里**只有 8 处**调用点、启动期**只执行 4 处**；
>   服务表 120 槽**全部**先被默认桩填充、只有 4 槽真登记 ⇒ **116 槽的登记者不在这份镜像里**。
> * **事件消费**：折叠后的 13 字节其实 `memcpy` 到全局 `0x40080020`（旧记录写的"发往资源 0x13A"是误读）；
>   该全局静态无真引用、5,000,000 条内**读 0 次** ⇒ 消费者不在可达路径。
> * **图标**：负结论闭合 —— 全镜像没有位图表，`glyph_blit` 只有 1 个调用者，调色板只有 1 处加载 ⇒ 菜单图形只能宿主自绘。
> * **第二核**：镜像里有**启动程序**（复位向量用 MIDR part `0xC09` 判身份 → 非 A9 则等 `0xC0001FFC==0xA55A5AA5`
>   → 跳 `0x02020100`），但**没有启动开关**（全镜像 SEV/WFE 各 0 条、无复位控制器写）——那一步由硬件负责。
> * **第二核按协议跑通**：入口从 「0x02020100」 改回**复位向量 「0x02000200」**（不用改 MIDR）后，
>   600,000 条跑满、16 KiB 拷贝 「0x020CC000→0x40000000」 字节全等、到 「0x020214FC」 后还继续跑 28 万条。
> * **第二核的两个旧疑问今天结案（2026-12-13 实测）**：
>   ① 「0x00100000-0x001027FF」 **不是"缺装载来源"** —— 全镜像只有 1 张装载表（10 项，目的 0/10 落在该区）、
>   282 个静态站点里可作写基址的 **0 个**、A9 跑满 3,539,094 条对该区 **0 写 0 读 0 取指**、第二核 1,036 次写**全是栈帧**
>   ⇒ 它是零初始化的栈区，本来就不该被装载（_analysis/m25_loader_report.md）。
>   ② 卡在 「0x3C」 的原因查明：第 **16,480** 条固件自己 「mcr p15,0,r1,c1,c0,0」 写 SCTLR=0x00C5127F（**打开 MMU**，
>   TTBR=0x40000000；DACR=0x5555FFFF）；页表里 「0x0-0xFFFFF」 的段描述符 0x912 = **dom8(client) + AP=2（用户只读/特权读写）+ XN=1**；
>   第 **59,312** 条由 「subs pc,lr,#4」 进 User 模式，第 **418,334** 条在 User 模式下 「b 0x3C」 ⇒ 取指被 **XN=1** 拒绝 ⇒ **prefetch abort（真机同样如此）**。
>   **E54 更正（2026-12-15）**：AP=2 **不是**「仅特权」（那是 AP=1），不挡 User 取指；**唯一阻塞是 XN=1**；
>   固件 DACR 实为 **0x5555FFFF**（dom0–7 manager / dom8–15 client，不是 0xFFFFFFFF）；「真机两条都阻止 / 模拟器只看 XN /
>   清 XN 顺带放松 AP / 诚实边界第 15 条」均**作废**（证据 [_analysis/m41_report.md](_analysis/m41_report.md)）。
>   **而且固件根本不打算恢复**：pabt 向量 `0x0C -> 0x3764`，尾跳打印链 `0x0100F7F8 -> 0x020B5278`，
>   把格式串交给 vsnprintf 家族（`0x02027610`），然后 `b .` **永久死循环**。
>   **E48 更正**（2026-12-14 实测）：镜像里**没有** "Fatal Error" 字样（全镜像搜 `Fatal` 0 命中）；
>   三条串是 `C Core Undefined Instruction` / `C Core Prefech Abort` / `C Core Data Abort before PC-%08X!\n`
>   （`Prefech` 是固件自己的拼写），与向量**没有错位**，打印值是 **LR = 故障地址 + 4 = 0x40**，不是故障地址。
>   所以真机上这次 abort 的结果是「打印固件自己的文本 + 停住」，不是「自己解掉」。
>   **严格模式现在把这条路径如实报出来**（E47）：`run_demo.py --core2` 会打印
>   「固件致命路径：prefetch abort @ 0x0000003C（来自 0x0100F3A8，mode=0x10）」+ 固件原文 + 「b . 永久停住」。
>   **`run_demo.py --core2-fatal` 会真的执行那个处理器**（E48）：按 ARM 语义投递到 0x0C →
>   实测输出 `C Core Prefech Abort before PC-00000040!`、42 次 UART 半字写、停在 `0x376C` 的 `b .`。
>   执行它需要两处**显式标注的宿主辅助**（运行期清页表 XN 位、补 UART TX-ready；镜像零改动）；
>   默认 `--core2` 不执行，只如实报告。（旧说法「Unicorn 无法执行 AP=2 页」经 m31d 矩阵证伪：
>   阻塞点是该段页表项的 **XN=1**，不是 AP；只清 XN 一位即可执行。E54：清 XN 是单一 XN 改动、不涉及 AP；
>   真机同样允许 AP=2+XN=0 的 User 取指。）
>   因此 「run_demo.py --core2」 如实报这个卡点；「--core2-diag」 是**明确标注的诊断模式**（跳过那次 SCTLR 写），
>   可越过该路径继续跑（实测 2,000,000 条、零非 SVC 异常、走通 thunk→0x3C→0x40→代码 SRAM），**不是真机语义**。
>   「--core2-svc-fw」 把 SVC 改走**固件自己的向量**（0x08 → 0x377C，E52）：1104+ 次 SVC 全经固件入口、
>   里程碑与直投一致；同样含两处显式标注的宿主辅助（清 XN——只改 XN、不涉及 AP；补 CP15 c7 完成语义）。
> * **门禁**：`pytest tests -q` **475 过 / 1 跳过**（共 **476 项**；2026-12-13：333 → 405 → 429 → 434；2026-12-14：+3 E48、+3 E49、+22 字形图集、+4 seed、+2 SVC 模式 → 468；2026-12-15：+6 E54、+2 G3 → 476；+5 soak/守卫 → 481；2026-12-16：+4 E56、+5 E57 → 490）、
> * **pytest 偶发 0xC0000005 已定位并修复（E49）**：不是用例失败 —— 解释器退出时释放 Uc，而 `k3ii-session` 守护线程
>   还在 unicorn `emu_start` 里（minidump：unicorn.dll 读已释放地址）。修法：`session.close()` 置停止标志 +
>   `run` 分片（10 万条/片）+ `run_ui` 兜底 `os._exit`。A/B 实测：正规 API **8/8 干净**，
>   绕过分片的对照 **4/4 崩**（`_analysis/m32_crash_fix_verify.py`）。套件侧 2/24 的具体触发链仍未钉死。
> * **跨会话字形图集（E51）**：固件画的 24×48 字形按 `(字符,前景,背景)` 落盘复用，冷启动首访根页
>   **1602.5 → 7.3 ms（−99.5%，n=3）**、端到端（含建机器）**3069 → 1402 ms（−54.3%）**；像素逐字节相同
>   （721/721 格 0 差异、整页差异字节 0）。图集**已入库**（`_analysis/atlas/glyphs.bin`，41,824 B / 721 条；2026-12-15 G3），
>   干净克隆也走 7.3 ms 路径；重建 `python _analysis/atlas/atlas_build.py`（28 s）；缺失/指纹不符自动回退现状。
>   自检 `python run_ui.py --selfcheck` 会打印「字形图集：ok=… entries=…」。
>   `check_all --fast` 四项全绿、`run_demo.py` 三模式退出码 0/0/0、`run_ui.py --selfcheck` 退出 0。
> * **两张真截图**（`--screenshot` 直出，不是合成）：
>   [检查点路线](docs/images/k3ii-ui-window.png)（744×602）、[冷启动路线](docs/images/k3ii-ui-cold.png)（658×602）；
>   合成示意图（机身示意 + 背屏 1:1）：[k3ii-virtual-camera-preview.png](docs/images/k3ii-virtual-camera-preview.png)
> * 直调协议成文：[直调协议](docs/PENTAX-K3II-直调协议-2026-12-13.md)；今日实测记录：[自主推进-2026-12-13](docs/PENTAX-K3II-自主推进-2026-12-13.md)、[自主推进-2026-12-15](docs/PENTAX-K3II-自主推进-2026-12-15.md)。
>
> **当前状态（2026-12-09 05:40，历史）**
>
> * **一条命令看虚拟相机**：`python run_ui.py --camera`（机身三面 + 背屏/取景器里的**固件字库渲染**菜单页 + 顶面肩屏）；
>   `--selfcheck` 不开窗自检三种屏幕源；`--auto` 自动刷新；`--theme studio` 换机身主题。
> * **B2 档已打通**：固件自己的文本渲染器 `0x0282AC54` 出像素（一次渲染 87,389 条 / 0.21 s），
>   同一块缓冲交给固件自己的层上传 `0x024F4D14` 后 DPU 捕获**逐字 4,608/4,608 = 100%**。
> * **M13 判定会已达成**：四条独立证据（60,000,000 条内 14 个界面站点 0 命中 / 服务注册表 **4-120** /
>   SVC 处理 47 次全走 `r1<=0` 分支 / 调试 UART 0 写）⇒ **B1「自然调度」关闭**。
> * **性能修复**：脱离上下文直调固件函数曾慢 8 倍（返桩代码块进了 Unicorn 翻译块缓存），
>   直调前 `uc.ctl_flush_tb()` 后恢复正常；`bring_up` 全链 **0.41 s**。
> * **门禁**：`pytest tests -q` **333 项全过**、`check_all --fast` 四项全绿、`run_demo.py` 三模式退出码 0/0/0。
> * 全部实测记录：[自主推进-2026-12-09](docs/PENTAX-K3II-自主推进-2026-12-09.md)；
>   收口文档：[v13.0](docs/PENTAX-K3II-收口-v13.0-2026-12-09.md)。
>
> **当前状态（2026-12-05，历史）**
>
> * **A9（主核）：达成。** 严格基线稳定 —— 3,539,094 条 / idle-wfi / 控制台 `Root` / 设备写 1,247 / 未映射 0 / 37 设备；
>   `_analysis/profiles.py P-cold` 可复现，`tests/test_run_profiles.py` 钉住。
> * **内核与事件机制：已验证正常。** 唤醒核心 `0x0212A810` 的「置位→摘链→写结果→make_ready→按模式清位」逐步实测正确；
>   整场启动发生 **98 次**真实事件投递；任务确实在醒↔等循环里运行。
> * **按键映射：部分完成。** 固件自己的**折叠代码**（`CSwitchService`）已验证并有 20+ 项测试；
>   但**采样**（`CMatrixSwitchService` → `0x010026D8`）位于 `0x01000000` 段、**只在 C-Core 上跑**，
>   自然启动里跑不到 —— 目前由 `k3ii/host/keypad.py` 的 host 探针显式驱动。看效果：`& $PY -m k3ii.cli.keys`
> * **屏幕显示：链路已闭合 + 固件绘制内容可上屏（B2）；自然帧仍未达成。**
>   * **能做**：零补丁直调固件的层上传函数 `0x024F4D14` —— 提交寄存器 `0x2080001C` 被写成 `(M<<8)|N`，
>     五个层窗口与字节展开窗口都被写，DPU 模型捕获到帧并导出 2048×368 调试图。
>     代码 `k3ii/host/display.py`，验收 `tests/test_host_display.py`（8 项），演示 `python run_demo.py --screen`。
>   * **不能**：出自然帧。显示任务（事件句柄 105/106/107）整场收不到事件；P-cold 全程显示控制器**零读写**；
>     强行唤醒后不是在 pump `0x024F4ABC` 里空转（约每 4,500 条一次，写 12 个寄存器全零，计数器 `+0x50/+0x38` 一路下溢），
>     就是被 `drv_upload 0x024F41A8` 的门禁挡回（能力 `[fp]`/`[fp+4]` 为 0、描述符 `+0x10` 为 -8、描述符宽为 0）。
>   * **为什么**：内嵌 C-Core 子程序里**没有任何**显示驱动结构的引用（0 处）——缺的是 A9 侧的显示服务/UI 层状态，
>     它由从未被投递的事件驱动。详见 [方向评估 v8.0](docs/PENTAX-K3II-方向评估-v9.0-2026-12-06.md) §7 与总表 §2.7。
>   * **2026-12-06 收尾：显示全程已做成可复现命令。** `python run_demo.py --bringup` 从检查点续跑，
>     在真实任务上下文里依次调用固件自己的 `init / claim / setmode(flag=1) / setlayers / drv_upload`；
>     实测五步返回 0，提交寄存器写 1 次、DPU 捕获 1 帧（上传写 7,200 条），导出 `_analysis/frame_bringup.png`。
>     代码 `k3ii/host/display_bringup.py`，回归 `tests/test_display_bringup.py`（5 项，缺检查点时跳过）。
>   * **已修好的硬件缺口（2026-12-06）**：DPU ID 寄存器 `0x20800514` 按固件期望读作 `0x20`（模型假设 H-DPU-3）后，
>     显示模块 init `0x024F3100` **首次返回 0** 并真的创建两个内核对象；`setmode 0x024F320C` 仍需要任务上下文，
>     在**任务上下文**里调用则返回 0，并把上传能力写成 1280×720（host 探针拿不到锁，一律 -5）。
>     门禁链现已逐级定位到第 4 级：④ 模块状态 `0x4041E878+0x0C` 恒为 0（只有显示服务会写它）——见总表 §2.7.4。
>   * **2026-12-06 晚：上传全链已走通。** `init -> claim -> setmode(flag=1) -> setlayers -> drv_upload -> layer_upload`
>     全部返回 0，提交寄存器 `0x2080001C` 被写 1 次、DPU 捕获 1 帧（上传写 7,200 条），
>     产物 `_analysis/frame_natural.png`，脚本 `_analysis/natural_frame.py`。
>     关键发现：`setmode` 的**第一个参数**就是模块状态 `+0x0C`（`0x024F348C`），以前一直传 0。
>     仍缺：应用层把描述符 `0x40B6280C` 填起来（现在 `+0x10 = -8`、宽 4），以及帧内容（全 0）。
>   * **2026-12-09：B2 档「固件绘图核心直调」达成 —— 固件画的像素能上屏了。** 宿主直调固件文本渲染
>     `draw_string 0x0282AC54`（字库 `0x029E1170`/`0x029E1314`、调色板 `0x029E399C`、col×24 / line×48 像素），
>     画好的缓冲经固件层上传 `0x024F4D14` 进 DPU，DPU 捕获与源缓冲**逐字相同 4608/4608 = 100%**。
>     入口 「python run_ui.py --fwtext」 / 「--fwmenu」（见 §0.5.1）。**像素由固件画，触发者是宿主**；
>     界面统一标注「固件字库渲染 · 宿主触发（非自然调度）」。
>   * **2026-12-13：「触发 / 推帧」两个问题都给了硬计数答案（负结论）**（_analysis/m25_draw_report.md）：
>     **触发 = 宿主** —— 标准启动两个窗口（复位 3.5M 条 + 成熟启动态 1,001,820 条）里，4 个封装起点、4 个调用点、
>     draw_string、glyph_blit，以及往上 3 层的 **100 个函数 / 258 个调用点**命中**全为 0**（正控 SVC 派发 3,641 次）；
>     **推帧 = 宿主** —— 「bl 0x026FEB30」 是一次性单例 getter（0 条 store），「b 0x026FEBAC」 → 「0x0272C628」 是
>     **D-cache 全清+无效化**（0 条 store），DPU 窗口 「0x20800000-0x2082FFFF」 两个动态窗口里写 **0 次**；
>     另外 **用户菜单文本不走这条链**（168 条常量串全是 ASCII，落在编码文本块 「0x02E38F53-0x02E50217」 的引用 **0 条**）
>     ⇒ 现有「宿主解码 → 固件绘制」的标注**是对的**，口径不需要改。
>   * **2026-12-13 19:1x–19:2x：字形级缓存接进界面 —— 换页 5.8 s → 3.8 ms（1523×），像素逐字节相同。**
>     `k3ii/ui/glyph_cache.py`（同一 `(字符,前景,背景)` 只让固件画一次）+ 接进 `k3ii/ui/frame_cache.py`
>     的 `glyph_cache=` 参数；实测（`_analysis/m25_glyph_e2e.py`，P-resume 真固件、17 行整页）：
>     行级缓存现状 **5802.4 ms/次换页** → 行级+字形缓存 **3.8 ms**，两页缓冲 **1,253,376 字节逐字节相同**；
>     冷填充 89 个唯一组合 2536 ms（首帧就比 5807 ms 便宜），命中率 95.6%。
>     `--auto` 循环实测（6 行菜单）：首帧 1631.6 ms，之后换选中项只重画 1–3 行 = **225.3 / 480.6 / 207.8 ms**
>     （这几行里出现的**新字符**要付冷填充 ~22 ms/字；同一批字符再次出现即纯拷贝）。
>     另：**像素没变的帧不再重编码 PNG**（`info["png_reused"]`）——「原页重画」**38.4 ms → 0.4 ms**。
>     界面级 `capture()` 实测（冷行改为「整行画一次再收割」之后，7 次样本）：首访根页 **1.35–2.38 s（方差大，受机器负载影响）** →
>     **再次访问 34–70 ms（约 1/20–1/40）**；无变化帧另有 PNG 复用优化（38.4 → 0.4 ms）。见 `_analysis/m25_ui_glyph_measure.py`。
> * **C-Core（第二核）：未完成，已按计划止损。** 2026-12-05 修掉了两个模型 bug ——
>   SVC 的 `lr_svc` 约定（`LR = pc` 而不是 `pc+4`）与 `intno` 语义（实测 svc=2/bkpt=7/smc=13）。
>   效果：从「约 42 万条必跑进 DRAM」改善为「**42 万条处干净停机、现场完整**」（unknown_intr 记录）。
>   **2026-12-13 结案：「pc=0x3C 处的 PrefetchAbort（该页 rwx、内容合法、可读，原因未明）」不再是未解** ——
>   第 16,480 条开了 MMU 之后，「0x0-0xFFFFF」 的段描述符 0x912 = dom8(client) + AP=2（用户只读）+ XN=1，
>   而第 418,334 条它在 **User 模式**下 「b 0x3C」 ⇒ 取指被 XN=1 拒绝 ⇒ 真机同样 abort（E54 更正：AP=2 不是仅特权、不挡 User 取指）。详见 _analysis/m25_core1_report.md §6 与 _analysis/m41_report.md。
>   按《v7.0》§4.3 的止损条款，**判定为“无真机参照时不可解”，M2 收束**，详见主记录「M3-C」段。
>   按键的矩阵采样（`0x010026D8`）仍未被自然调用，因此**按键仍靠 host 探针驱动**。
> * **冻结基线另有一份机器可读副本**：`_analysis/baseline.json`（由 `python _analysis/make_baseline.py` 生成，
>   权威判据仍是 `tests/test_run_profiles.py`）。
>
> 详细过程记录见 [docs/PENTAX-K3II-自主推进记录-2026-12-05.md](docs/PENTAX-K3II-自主推进记录-2026-12-05.md)（31 万字节，末尾有索引与恢复指引）。

---

## 0. 检查点（`--bringup` 与显示回归的前置条件）

```bash
python _analysis/make_checkpoint.py     # 严格模式跑到 1.14e9 条后保存 _checkpoints/boot.k3s（约 30–60 分钟）
```

为什么需要：**显示任务要到 tick≈11238 才批量创建**（84 个任务一起启动），全新启动 3.6M 条（≈35 tick）
根本走不到那一刻；实测在没有检查点的全新启动上投递显示事件后，pump `0x024F4ABC` 命中 0。
检查点不进 git（`_checkpoints/` 被忽略），换机器必须重新生成。没有检查点时 `run_demo.py --bringup` 会给出提示并以退出码 3 结束。

对外收口文档：[技术报告](docs/PENTAX-K3II-技术报告-2026-12-08.md)（目标、已达成项、显示栈五层图、地址索引、未解问题）；
过程记录：[自主推进记录](docs/PENTAX-K3II-自主推进记录-2026-12-05.md)。
> 交付态与维护判据：[分析与总结 v10.0](docs/PENTAX-K3II-分析与总结-v10.0-2026-12-08.md)
> 与 GFX100S 的对比与「做虚拟界面」工作量估算：[对比与工作量](docs/PENTAX-K3II-与GFX对比及虚拟界面工作量-2026-12-08.md)。
> 三阶段实施计划（A 虚拟界面 → B 固件自绘 → C 完整机身）：[实施计划 v11.0](docs/PENTAX-K3II-三阶段实施计划-v11.0-2026-12-09.md)。
> **接下来的执行计划（差距诊断 + 逐轮队列 + 六步协议 + 止损）**：[自主长程计划 v14.0](docs/PENTAX-K3II-自主长程计划-v14.0-2026-12-13.md)。
> 上一版计划（已执行完）[v12.0](docs/PENTAX-K3II-自主长程计划-v12.0-2026-12-09.md)。

---

## 0.5 虚拟界面（`run_ui.py`）

```bash
python run_ui.py                    # 默认：有检查点就抓**固件自己上传的一帧**；没有就退到状态面板
python run_ui.py --cold             # 强制冷启动（不看检查点）：只有状态面板，会明确标注「固件尚未绘制」
python run_ui.py --no-capture       # 打开窗口但不自动抓帧（想自己点按键时用）
python run_ui.py --screen-scale 3   # 抓帧渲染倍率（默认 2；只影响显示缩放，不改固件像素）
python run_ui.py --fwtext           # 屏幕区改用**固件自己的字库渲染器**画状态（B2 档，2026-12-09 新增）
python run_ui.py --fwmenu           # 屏幕区显示一页固件字库菜单：4WU/4WD 上下移、4WOK 进入、MENU 返回（m46；宿主演示）
python run_ui.py --body             # 窗口上方加机身外壳（正/背/顶三面矢量示意；背屏会镜像屏幕图）
python run_ui.py --body --theme studio   # 机身主题（dark / studio）
python run_ui.py --camera           # 同上的简写：一条命令看「虚拟相机」（机身 + 背屏固件字库菜单 + 肩屏）
python run_ui.py --camera --auto    # 再加自动刷新（1.5 s 重画一次；只对固件字库类廉价源生效）
python run_ui.py --cold --camera    # **没有检查点也能看固件字库菜单**（冷启动 11.3 s；bring-up 帧自动降级）
python run_ui.py --selfcheck        # 不开窗口：三种屏幕源各抓一次并打印耗时，全部成功才退出 0
python run_ui.py --body --fwmenu    # 推荐组合：机身 + 背屏里的固件字库菜单 + 顶面肩屏状态
```

| 参数 | 作用 | 备注 |
|---|---|---|
| （无） | 有检查点 → 抓固件自己上传的一帧；无检查点 → 状态面板 | 检查点 `_checkpoints/boot.k3s` 不进 git |
| `--cold` | 强制冷启动，不读检查点 | 只能看状态面板 |
| `--no-capture` | 打开窗口但不自动抓帧 | 抓帧前会先恢复一次检查点（约 1.4 s） |
| `--screen-scale N` | 抓帧渲染倍率，默认 `2` | 只对默认源生效；`--fwtext`/`--fwmenu` 走固件像素，不受影响 |
| `--fwtext` | 屏幕源换成 `FirmwareTextSource`：固件字库画状态三行 | B2 档；必须标注「固件字库渲染 · 宿主触发（非自然调度）」 |
| `--fwmenu` | 屏幕源换成 `FirmwareMenuSource`：一页 6 行菜单 | B2 档；两个 B2 开关同时给时 `--fwmenu` 优先；m46 起按键条第二行加 4WU/4WD/4WL/4WR/4WOK（走固件采样 0x0209BFE8） |
| `--body` | 窗口上方显示机身外壳（`k3ii/ui/body.py`，49 图元） | 背屏**和取景器**都会镜像屏幕图；点机身按钮有 130 ms 按下反馈；顶面肩屏是**宿主绘制**的状态文本 |
| `--theme dark\|studio` | 机身主题（配合 `--body`） | 工具栏还有「主题」按钮可运行时切换 |
| `--camera` | 等价于 `--body --fwmenu` | m46 改：4WU/4WD 上下、4WOK 确认进入子页、MENU(KEY90) 返回上级（键名固件名/动作手册 PDF p.11；接宿主演示菜单仍是推断；旧 KEY90/91 上下、S1 进入、S2 返回已删） |
| `--auto` | 自动刷新（默认 1.5 s 一次，每拍推进 100k 条），工具栏「自动」也可切换 | 只对廉价源生效；TICK 会真的往上走（一页渲染 1.3 s，见推进记录 §37） |
| `--selfcheck` | 不开窗口的自检（三种屏幕源各抓一次 + 打印标注与耗时） | 全绿退出 0，失败退出 4；适合换机器后先跑它 |

![虚拟相机示意图](docs/images/k3ii-virtual-camera-preview.png)

> **上图是"合成示意图"，不是窗口截图**：机身是矢量示意（`k3ii/ui/body.py`）、
> 背屏（以及取景器窗口）里是**固件字库渲染**的菜单页（`draw_string` + 字库 + 调色板）、
> 顶面肩屏是**宿主绘制**的状态文本；点机身按钮会触发它映射到的固件按键（`k3ii/ui/keymap.py`）。
> 真正的窗口请运行 `python run_ui.py --camera` 看。

**五页菜单总览**（每页都是固件 `draw_string` 画的；文案全部来自固件文本库原文）：

![五页固件原文菜单](docs/images/k3ii-fwmenu-5pages.png)

**真窗口截图**（`EnumWindows` + `GetClientRect` + `ImageGrab`，不是合成；状态栏里
`ticks=` 是宿主计数、`fw_tick=` 是固件自己数出来的字段 `0x403081E0`）：

![模拟器窗口（真截图）](docs/images/k3ii-ui-window.png)

> 重跑这条截图：`python run_ui.py --camera --screenshot docs/images/k3ii-ui-window.png`
> （起窗口 → 画完第一帧 → 只截**客户区** → 自动关掉；不伪造，截的就是窗口当下显示的东西）。
>
> **无检查点也能出固件字库页**（冷启动路线，`--cold`）：`docs/images/k3ii-ui-cold.png`
> 就是 `python run_ui.py --cold --camera --screenshot …` 直接截的，状态栏里
> `boot=cold`、`ticks=35` / `fw_tick=34`（宿主 35、固件字段 34，两个独立来源互相印证）。

窗口 = 机身画布（可选）+ 屏幕画布 + 6 个虚拟按键（AF / S1 / S2 / KEY8F / KEY90 / KEY91）+ 状态栏（m46 起 `--fwmenu/--camera` 另有第二行 5 个矩阵导航键 4WU/4WD/4WL/4WR/4WOK：标签按固件名，走固件采样 0x0209BFE8）。

* 按键点击走**固件自己的折叠代码**（`0x0209C72x` 快路径），状态栏出现 `keys=dirty` 即表示已触发；**m46 更正**：直读键里只有 S1→mode 3（0x42→byte5.bit4）与 KEY91→mode 2（0x91→byte5.bit7）有已验证快路径；AF/S2/DISP/MENU 不再假调 mode 2（状态栏如实说无快路径）；
* 抓帧前会自动用检查点恢复一次（约 1.4 s）—— 因为折叠会让调度器停摆，详见 [实施计划 v11.0](docs/PENTAX-K3II-三阶段实施计划-v11.0-2026-12-09.md) §8.4；
* 代码：`k3ii/ui/`（`layout` 纯函数 / `session` 会话线程 / `input` 按键 / `screen` 屏幕源 / `app` 窗口）。
* **m46（2026-12-16 晚）**：`--camera/--fwmenu` 菜单导航 = 4WU 上 / 4WD 下 / 4WOK 确认进入 / MENU 返回上级（旧绑定已删；接宿主演示菜单仍是界面演示/推断）；矩阵导航键走固件采样 0x0209BFE8（`InputBridge.tap_matrix`）；详见 [m46 报告](_analysis/m46_matrix_menu_keys.md)。

### 0.5.1 屏幕内容的下一条路：固件绘图核心直调（B2，2026-12-09 发现）

> **性能修正（2026-12-09 05:30）**：脱离上下文的固件直调（本文件所有 `k3ii/host/*` 探针）
> 原先会在「机器跑过一段之后」慢 8 倍，原因是返桩代码块进了 Unicorn 的翻译块缓存、后续钩子不生效。
> 直调前加 `uc.ctl_flush_tb()` 后：一页 6 行固件文本 **0.21 s**（原 1.7 s）、
> 整条 bring_up **0.41 s**。详见推进记录 §37。

60,000,000 条稳态窗口里，**14 个界面站点全部 0 命中**（`draw_string 0x0282AC54`、`present 0x02752FA4`、
`drv_upload 0x024F41A8`、键轮询 `0x0209C02C` 等，见 `_analysis/m14_b0_watch.py`）——
但**静默不等于不可用**：

| 事实 | 地址/值 | 脚本 |
|---|---|---|
| 固件自带文本渲染 `draw_string(fb, s, x, y, 5×float 颜色)`，字符步进 24 像素 | `0x0282AC54` | `_analysis/m14_b2_strdraw_probe.py` |
| 固件自带字形点绘（2bpp 命令流 → 32bpp） | `0x0282A940` | `_analysis/m14_b2_glyph_probe.py` |
| 帧缓冲是**固定地址**（`0x0282A938` 返回常数） | `0x4040A8C4` | `_analysis/m14_b2_fbctx.py` |
| 字库表 / 字形数据 | `0x029E1170` / `0x029E1314` | 既有 `_analysis/font_decode.py` |

⇒ 按「固件字库渲染 · 宿主触发（非自然调度）」这条路，可以直接得到**固件代码画出的像素**，再走已通的 `drv_upload → 层提交 → DPU` 上屏。

**已实现（2026-12-09 03:00）**：`k3ii/host/fwtext.py`（`FirmwareText.draw/save_png/stats`）+
`k3ii/ui/screen.py` 的 `FirmwareTextSource` + `run_ui.py --fwtext`。
实测：固件画的 `PENTAX K-3 II` / `MENU` / `ISO 400` 三行已出图（`_analysis/frame_fwtext.png`），
且同一块缓冲经固件层上传函数 `0x024F4D14` 写进 DPU 窗口时**逐字相同 4608/4608（100%）**。
界面在状态栏强制标注「固件字库渲染 · 宿主触发（非自然调度）」。

```bash
python run_ui.py --fwmenu        # 窗口里出现一页固件字库菜单；点 KEY90/KEY91 换选中项（反显随之移动）
```
（下面这条是 12-09 旧绑定的历史记录；**m46 起菜单导航已改为 4WU/4WD + 4WOK + MENU**，见 §0.5 的 m46 说明。）
实测（`_analysis/m14_r06_ui_smoke.py`，2026-12-09 03:40）：启动 1.6 s → 首屏选中 `REC MODE` →
点两次 `KEY91` → 选中依次变成 `IMAGE QUALITY` / `AF MODE`，屏幕区图片同步重画（`_analysis/frame_ui_menu.png`）。
这就是 v12.0 的 R01/R02（里程碑 M14），也是目前唯一既零补丁、又能产出固件像素的路线。
（界面统一标注「固件字库渲染 · 宿主触发（非自然调度）」——不冒充自然调度。）

### 0.5.2 真机显示（路线 A：`--realscreen`，m45 → m76 / v22 窗口可用性）

> **不是固件 UI**：这是宿主按 K-3 II 官方英文手册（`_analysis/refs/k-3-2.pdf`，不入库）的字段表/画面做的**近似复刻示意**——
> 渲染模块全部像素由 PIL 画（只 import PIL/stdlib，不 import unicorn/machine）；字段名/选项是手册原文，数值是**手册示例**（非机内状态；注意：--realscreen 整条运行仍启动 EmulatorSession，LIVE/4WL/4WR/4WOK 走固件矩阵采样、S1/KEY91 走折叠快路径），
> 不是固件像素、不是真机截图。DISP 切页是界面行为演示；DISP 是否等同手册 INFO 键未实机证实。

```bash
python run_ui.py --realscreen     # 四屏 + Playback 组 + 宿主演示菜单 P2（5 类 14 页签只读目录 + 可调 Image Capture Settings 子菜单）；13 键 2 行 7+6
```

| 页 | 手册页（印刷 / PDF） | 内容（宿主绘制近似） | 进入 |
|---|---|---|---|
| Status Screen（初始） | 印刷 p.10 / PDF p.12 | 26 字段近似版式：P USER1 HYPER、1/4000、F5.6、ISO 12800、EV 条（-5 4 3 2 1 ▲ 1 2 3 4 +5）、SPOT/AF.S/AWB、RAW/JPEG 12345、±框+1.0（#19）、2000（#26）等；**26/26** 字段均有近似图形/文字（m59：补 #3 竖片+方框+斜笔、#21 盾形徽章+内框、#24 照片+8 辐色轮；#2 星标=AE Lock、#26 卡图标+2000、#11 EV 框左上对角 ± 方框按编号图；#14/#23 页图编号引线与可见 SPOT 矛盾→按可见内容不换位；`STATUS_LIST_ONLY = ()`） | 启动 |
| Control Panel | 印刷 p.12 / PDF p.14 | 28 项字段表**原文**；画面 **m73 A 模式 24/28 + m76 Live View 24/28 / C 模式 20/28**（LV 与 A 同 rect、#16/#17 不同；C 不画 5,10–14,19,22、无宽值行、#23 高亮推断；三屏并集 28 非任一屏 28/28）；panel 页 **4WL/4WR 循环 A→LV→C→A 为宿主演示**（非真机切面板键）；含 #28 推断箭头（借 C 图）、#20 星=质量推断等；**不是**像素级复刻。预览 `docs/images/k3ii-realscreen-panel{,-lv,-c,-variants}.png`（合图 `ada07d7de645`） | 按 DISP (KEY8F) 三态；panel 内 4WL/4WR 切变体 |
| Shooting Info Display selection | 印刷 p.13 / PDF p.15 | 取景器 4 项原文：Status Screen / Electronic Level / Display Off / Electronic Compass（浮层近似；**仅显示**，C/D/E 选择未实现）；Live View 的 2 项只存常量 | 再按 DISP |
| Live View（Standard Information Display） | 印刷 p.11 / PDF p.13 | 26 字段 HUD + 示例值（P/AWB/HDR AUTO/1/2000/F2.8/1600/99999/+1.7EV/±0EV/RAW）；**背景是 "LIVE VIEW placeholder" 占位（无相机输入，不是取景）** | 按 **LIVE**（宿主演示键；手册是 K，非真机 K） |
| **Playback 组（m60，v19.0）**：Standard Information Display | 印刷 p.14 / PDF p.16 | 回放画面**占位** + 右上 `1 100-0001`、`AEL`/`RAW` 徽标 + 底条 `JPEG 1/2000 F2.8 ISO 200 ⚡+0.3`（手册示例值） | 按 **PLAY**（宿主演示键；非真机 Playback(3)） |
| Playback Info Display selection（浮层） | 印刷 p.14 / PDF p.16 | 底=压暗 Standard；居中深灰盒白边；标题=当前高亮模式名（5 项原文：Standard / Detailed / Histogram / RGB Histogram / No Information）；5 图标横排；4WL/4WR 移高亮、4WOK 确认、DISP 取消 | Playback 内按 DISP |
| Histogram Display / RGB Histogram Display | 印刷 p.15 / PDF p.17 | 14 字段原文（`PB_HIST_ITEMS`）；Brightness=满屏占位+中下 22 柱示意直方图；RGB=左占位+亮度直方图、右 R/G/B 三面板（淡红/绿/蓝=宿主提示）；底条同 Standard | 浮层选 2/3 确认；非浮层 4WL/4WR 切换 |
| No Information Display | 印刷 p.14 / PDF p.16 | 仅回放画面占位 | 浮层选 4 |
| Detailed Information Display · Still 第 1 页（m61） | 印刷 p.14–15 / PDF p.16–17 | 38 项近似版式：缩略图+旋转角标、P/SHIFT、滤镜/Wi-Fi/锁/卡槽/100-0001、驱动/闪光/+1.0/色散、1/2000 F2.8 SR AF.S AF框、ISO 1600 +1.5 SPOT、5000K WB G1A1 HDR AUTO 55.0mm、JPEG 24M ★★★ + 7 图标、sRGB 日期时间、右栏 #36 + #37 7×±0；照片占位 | 浮层选 1（默认 p1） |
| Detailed Information Display · Still Page 2（m61） | 印刷 p.14–15 / PDF p.16–17 | 新字段 43–50（高度 0m / 方向 123° / N 36°45.410' / W140°02.000' / UTC 05/05/2015 10:00:00 / Photographer+warning / Copyright+warning）+ 回显 1,2,3,5,6,7,8；Movies 见下行；`fields_drawn=46, fields_total=50` | Detailed 内 4WR 下一页 / 4WL 上一页 |
| Detailed Information Display · Movies（m62） | 印刷 p.14–15 / PDF p.16–17 | **28 项**（无 2,10,11,12,18,20,23,27,28,30–34）：摄像机图标、滤镜/WiFi/锁/卡槽/100-0001、10'10"、1/125 F8.0 SR 麦克风 AUTO L R、ISO 1600 ±0.0 测光图标、5000K WB G1A1 55.0mm、Movie FHD 30p 两个 AUTO 图标、date/time、右栏 #36+7×±0；**KEY91 在此页切 Still/Movies（宿主示例；真机按媒体自动；0x21 未定名非真机键）**；并集 50 闭环 | Detailed 内按 KEY91（仅宿主示例） |

- **v34.2 uc-error 根因修复**：`KeyPad._invoke` 保存/还原 R0–R12+LR（修 `--auto` 3 次 run 后 matrix 采样破坏继续执行现场 → PC 0x40A01804 Invalid instruction）；v34.1 的 Session break/auto 停兜底保留；+1 回归 → collect 634；详见 [修复 v34.2](docs/PENTAX-K3II-修复-v34.2-2026-12-19.md)。
- **v35.0 Post-RC 扩展验证（m119/m120，不发布）**：`tools/ci_local.py --layer full` 首次实跑 **PASS 516.3s exit0**（9 步 rc0；pytest_full 356.32 / verify_all21.25 / verify_lv10.29 / verify_evening112.65 / selfcheck2.87 / demo_fast10.53 / docs步）；**1800s 四窗 auto soak PASS**（360采样/auto360/360；WS193.05→194.95/最高195.16MiB；Private最高167.76MiB；CPUΔ109.8s；句柄487–493/GDI204–209；exit0；`ui_soak_1800.*`）；**600s forest 四窗 auto soak PASS**（120采样/auto120/120；WS193.45→194.96/最高195.51MiB；Private最高168.17MiB；CPUΔ35.21s；exit0；`ui_soak_forest600.*`）；**forest 四窗 3600s（1小时）auto soak PASS（m123）**：720采样/auto720/720；raw+可见 bounds稳定全在2560×1392；WS192.86→194.61/最高194.77MiB；Private最高167.26MiB；CPUΔ214.44s；GDI204–210；句柄487–499平台（非持续增长）；exit0；`ui_soak_forest3600.*`；；**compact125 四窗 1800s soak PASS（m122）**：sim1366×728/scale1.25/`--panels --auto` 30min；360采样/auto360/360；DWM 可见外框稳定全在 sim 工作区（main[165,8,1036×704]/float[9,2,623×470]/body[33,26,948×320]/controls[57,25,718×701]），raw GetWindowRect 因 controls 不可见边框底733>728 仍 false 如实保留；WS193.17→194.96/最高195.00MiB；Private最高167.32MiB；CPUΔ107.86s；句柄487–493；exit0；`ui_soak_compact125_1800.*`；；**3600s（1小时）四窗 auto soak PASS（m121）**：720 采样/auto720/720；WS 197.00→197.87/最高198.48MiB；Private最高168.77MiB；CPUΔ217.73s；GDI204–210；句柄初始639→回落540平台（min539/max639 非增长）；raw/可见 bounds 稳定/在work；exit0；`ui_soak_3600.*`；**C3 重试（m121，仍未验）**：本次 activate 后只读 Win32 实测探针到达前台（TkTopLevel hwnd6686986），窗口定向模拟点击仍不达 Tk（无 INPUT），一次 `useSystemInput:true` 等审批/交接 30s 超时未执行；未重试/未绕过/未自写 SendInput；watchdog 正常关闭无残留；C3 真实鼠标输入仍未验证、口径不变；；**可选 E4-lite 读表 watch（m120）**：P-cold 读4,355/写1,256、读地址仅4个真登记槽（0-based7/8/16/39=1-based8/9/17/40，从未读116空槽）；P-resume +10M条读0写0；静态字面量0；资产前后不变；不改变 Phase A 全负/止损/不可解锁结论，不称完整静态映射；测试保持684/源def670；报告 `_analysis/m119_post_rc_extended_validation.md`、`_analysis/m120_e4_service_table_reads.md`、E4脚本/输出 `_analysis/phase_a/e4_*`；仅本机 `--auto` 不外推小时级/真实菜单交互/真实DPI；C3仍未验；**未发布/未签名/无tag/无remote**。
- **v35.0 Post-D 加固与长稳复验（m117，不发布）**：`tools/ui_soak.py` 加 DWM 可见外框与 raw GetWindowRect 并记（in-work/stable 以可见外框为准）、sim 工作区判据、Win32 原型/返回值、exit_code 必须0、`--replace` 覆盖保护；`tools/build_portable.py` 预检先于删旧 out、PID 临时名、README 许可句与 NOTICES 一致、prefix license 元数据；重建当前 artifact：plan 1,883/130,609,951B、manifest 前 1,886/130,612,174B、含 manifest 1,887/130,636,958B（≈124.58MiB），zip **43,053,315B（≈41.06MiB）/SHA-256 `491efc72…382ac1b`/1,887 entries**（C4 时 e4f99069… 为历史）；解包 + 投毒 PYTHONPATH + `-sE` 的 `--ui-info`/`--selfcheck` 全过；`tools/doc_guard.py` 加未来时收据措辞模式（12 文件 0 命中）；`tools/real_input_probe.py` 入库（C3 仍未验，不冒充）；**900s 四窗 auto soak PASS**（180 采样/auto180/180；WS 193.08→195.14/最高195.26MiB；Private max167.43MiB；CPUΔ60.61s；句柄488–494/GDI204–210）与 **120s compact125 四窗（sim1366×728）可见界 PASS**（24 采样/auto24/24；CUA 实测可见 bounds main(165,8,1036×704)/float(9,2,623×470)/body(33,26,948×320)/controls(57,25,718×701) 全在 1366×728；GetWindowRect 不可见边框超出 5px 如实记 raw=false；C2 可见界声明成立；不外推小时级/多主题/真实菜单交互无泄漏）；测试计数保持 684/源 def 670；报告 `_analysis/m117_post_d_hardening_soak.md`；最终收据：`7f5f9a2` gate **684 passed/358.26s/四项388.5s/AV149/exit0@04:56:35**；`9f40621`（docs/注记）aux exit0、无字体 **204 passed,5 skipped/21.63s**；clean-clone `9f40621` zip10,768,969B/tracked4104/initial4106/collect684(1.81s)/focused192(22.1s)/fast30.3s/demo10.7s 全exit0；**reviewer-e Addendum-2：0 Blocker/0 剩余 Major；M1/M2 闭环**（余非阻断 Nit 已补写；不外推小时级/多主题/真实菜单交互）；收尾 doc_guard 12文件0命中/ci docs/release_check strict 见入口 §10。
- **v35.0 Phase D 工程化/发布准备（不发布）**：版本 **35.0.0**（`VERSION` + `k3ii.__version__` + CHANGELOG）；`tools/doc_guard.py` 占位符守卫；`tools/collect_receipts.py` 从 gate/clean-clone 日志自动抽数；`tools/ci_local.py` docs/fast/full 分层本地 CI；`tools/release_check.py` 只读发布前检查（版本/文档/collect/资产哈希/doc_guard/git/跟踪安全/可选便携 zip）；`docs/PENTAX-K3II-发布前清单-v35.0-2026-12-20.md`（NO-GO for public release，未发布/未签名/无 remote/tag；C3 真实输入未验等限制）、`docs/PENTAX-K3II-文档索引-v35.0-2026-12-20.md`、`CHANGELOG.md`、`_analysis/m115_phase_d_engineering.md`；`tests/test_d_engineering.py` +6 → collect 684/源 def 670/22 focused 181；不联网/不上传/不发布；最终 HEAD `1a2db2d` gate **684 passed/370.46s/四项401.9s/AV149/exit0**（test_d 6 pass）；辅助 exit0；无字体 **204 passed,5 skipped/23.13s**；clean-clone collect684(2.09s)/selfcheck2.9s/focused192(23.1s)/fast31.1s/demo11.2s 全 exit0；**reviewer-v35-d Addendum-2：0 Blocker/0 剩余 Major；B1/M1/M2 闭环**（余 1 非阻断 Minor：收尾措辞/守盲点，已改实据）；收尾 doc_guard 11文件0命中、ci docs、release_check strict 实跑通过；**未发布/未签名/无 tag/无 remote**。
- **v35.0 Phase A 只读时间盒（E1/E2/E3 全负，未解锁）**：E1 P-cold 3,539,094 idle-wfi/2 非 tick(handle20/22)；P-resume +20M/200tick=100 tick(handle128,mask0x02)+5 非 tick(handle60/121/126)，target105/106/107=0、位图0、commit0；E2 C-Core 诊断 2M/20块/SVC1445/里程碑一致，服务/事件/显示/按键 PC 与内存写全0；E3 强制 post 三工作位成功（位图[4,1,1]/state[1,1,1]）后 +20M 仅 7,088 次 DPU offset0x500 触发写+DISPLAY_STATE 7,088，commit/layer_upload/UI14/draw/present/descriptor=0、handle0xFFFFFFFF；对照全0；资产 sha256 前后不变；按 m107 全负分支止损，Phase A 零补丁只读不可解锁，不改产品基线/不冒充自然调度；报告 `_analysis/m114_phase_a_results.md`，脚本/输出 `_analysis/phase_a/`（3 脚本 + 3 UTF-8 输出）。
- **v35.0 Phase C3（真实系统输入 smoke，负结果未绕过）**：可见探针 + CUA 截图/布局日志；`win.click` 后台 dispatched 但 Tk 无输入，`app.activate` 被 Windows `FOREGROUND_DENIED` 拒绝，未绕过；真实 SendInput/UIA 本会话未验证，报告 `_analysis/m112_c3_real_input.md`，日志 `_analysis/m112_c3_input_probe.log`；不冒充真实输入通过。
- **v35.0 Phase C4（便携评估 + UI soak，不发布）**：`tools/build_portable.py` 实际构建离线完整 CPython3.13.12+Tk+unicorn2.1.4+Pillow12.1.1 目录/zip：plan 1,878/130,578,184B；目录 manifest 前 1,881 文件/130,580,267B、含 manifest 1,882/130,605,051B（≈124.55MiB）；zip 43,038,909B（≈41.05MiB）SHA-256 e4f99069…f2885765、1,882 entries、无运行/自检产物；`-sE -B` 隔离 user-site/PYTHONPATH（投毒 PYTHONPATH 解包副本实测 info/selfcheck/compact125 全过）；p0_image 必需、boot.k3s 可选、无字体、无 PyInstaller（未安装）；`--replace/--zip` 安全护栏（仅删本工具构建目录/拒绝危险路径/原子写 zip）；第三方 notices（unicorn wheel 无 license 文本已记录）；便携/解包目录 `--ui-info`/`--selfcheck`/真实 compact 125% `--screenshot`（1034×672）通过；`run_ui` pythonw stdout None guard；`tools/ui_soak.py` 真实四窗 `--auto` soak **30s/90s/300s 全 PASS**（6/18/60 采样，auto 6/6、18/18、60/60；bounds 稳定全在 work；WS 193.09–194.99MiB、Private 165.86–167.62MiB（30/90/300s 首末与峰值见 m113 §3.2），CPUΔ30s1.55/90s6.41/300s20.17s，句柄491–494、GDI204–210）；真实点击/滚轮仍未验（C3 前台拒绝，soak 不伪造输入）；`tests/test_c4_tooling.py` +5 → collect 678/源 def 664/22 focused 181；报告 `_analysis/m113_v35_c4_package_soak.md`、复核 `_analysis/m113_review_v35_c4.md`、截图 `docs/images/k3ii-v35-c4-portable-compact-s125.png`；reviewer-v35-c4 初轮 0 Blocker/3 Major/9 Minor/8 Nit，M1（detached pythonw 真 None 验证）/M2（空窗+metrics 缺失 fail、auto 阈值 N−1）/M3（replace/zip 安全+校验先于覆盖）与 Minor（`-sE` 隔离/自检产物清理/notices/缺口）已修；**addendum M1–M3 全部闭环、0 Blocker/0 剩余 Major（余 6 Minor+2 Nit 非阻断，详见 m113 §6/§7）**；修订后 gate `70db64a` **678 passed/361.92s/四项393.5s/AV149/exit0**；辅助/无字体 **198 passed,5 skipped**；clean-clone 全过；SHA-256/体积仅对应该次本地构建（zip 非字节可复现，未声称可复现构建）；C3 真实输入仍未验（m112）。
- **v35.0 Phase C2（响应式主窗 + 安全面板排布）**：`viewport.plan_responsive`；`TkApp` 按工作区 fit/定位：full 主窗 1034×1293+8+8，compact 建 Canvas+纵/横滚动条宿主（bar/screen/caption/keys/help/dials/params 全在滚动区）；`--ui-scale auto|0.75..2.0` 真正设 Tk scaling；`--realscreen --sim-workarea WxH` 模拟小屏（标题追「模拟工作区 W×H」+状态栏提示）；新 `panel_layout.py` 2D 打包：真实 2560×1392 work 下 float(1060,39,515×440)/controls(1578,39,587×658)/body(1060,700,790×312) 与 main(15,8,1036×1325) 互不重叠且全在工作区内（旧 1416>1392 单列失效）；小屏 tile_work/cascade 全 clamp 工作区；保存位置恢复 clamp；新测试 panel_layout 8 + c2_responsive 7（含映射窗口真实 canvas/xview/yview 断言、M4 滚轮不冲突、CLI 运行时审计）→ collect 673/源 def 659/22 focused 181；reviewer-v35-c2 初轮 0 Blocker/4 Major/6 Minor/4 Nit 已全部修；addendum M1–M4 全部闭环、0 Blocker/0 剩余 Major（余 5 Nit/Minor 不阻断）；修订后 gate `94b282e` **673 passed/351.74s/四项383.5s/AV149/exit0**；辅助/无字体193 passed,5 skipped；clean-clone 全过；报告 `_analysis/m111_v35_c2_responsive.md`、`_analysis/m111_review_v35_c2.md`；截图 `docs/images/k3ii-v35-c2-*.png`。\n- **v35.0 Phase C1（宿主视口/工作区/DPI 诊断基础）**：新 `k3ii/ui/viewport.py`（纯逻辑+只读 Win32：screen/work area/DPI/fit/compact 分类/clamp/sim-workarea 解析；不 import Tk/PIL/固件）；`run_ui.py --ui-info [--sim-workarea WxH]` 不建窗打印 JSON（本机实测 screen 2560×1440/work 2560×1392/dpi1.0/full/fit 1034×1293；模拟 1366×728→compact/fit 1034×672/simulated:true）；新 `tests/test_ui_viewport.py` 10 tests → collect 658/源 def 644；20 focused 166；reviewer-v35-c1 修复：chrome 宽 16 计入 full 边界 1066×1349/fit、`k3ii.ui` 包惰性导出使 --ui-info 不加载 unicorn/Tk/PIL、clamp 边界/严格输入/空 sim=退出2/来源字段/无资产隔离+运行时审计；报告 `_analysis/m110_v35_c1_viewport.md`；**尚未接入真实布局（C2）**。
- **v35.0 Phase B / Menu P2（宿主演示菜单目录）**：`hostmenu.py` 5 类 14 页签 / 91 顶层行 + 60 组内行（m106 PDF 渲染页核对）；`render_menu` 页签/类别高亮/7 行窗口/只读组子页（E-Dial 13 行窗口）；`RealStatusSource` 根页 4WL/4WR 跨类别切页签、4WOK 可调子菜单或只读 detail/提示、Playback 内 MENU→B1 并恢复原回放页（含 movie caption）；`CAPTION/SOURCES/help/run_ui` 同步；reviewer-v35-b 0 Blocker/2 Major（图例 P1 残留、报告误写 event_generate）与 5 Minor 已修（P2 图例、可见 Tk event_generate smoke、panel caption 改值后缀、60 子项全 golden、detail 窗口纯函数/提示断言、capture 拒绝 detail、未用 import/switch_tab 归零）；长 caption/help 压回预算 MAX_REQ 1293 / REQ_W 1017 / captionW 997；+14 测试 → collect **648**（源 def 634），19 UI focused 156 passed；详见 [入口 v35.0](docs/PENTAX-K3II-当前入口-v35.0-2026-12-20.md) / `_analysis/m108_v35_menu_p2.md` / `_analysis/m108_review_v35_b.md`。
- **v34.1 用户实测两条修复**：realscreen 主窗显式 `main_size=(1034,1293)`（外框 1036×1325）阻止 Tk 随 status/caption/help reqwidth 反复缩放；`Session._run_worker` 遇 `uc-error` 立即 break 不再逐条重试到 target，`_auto_step` 停自动刷新并提示，修掉「进菜单后卡死」；+2 session tests → collect 633；详见 [修复 v34.1](docs/PENTAX-K3II-修复-v34.1-2026-12-19.md)。
- **v34.0 realscreen MENU 恢复（宿主演示菜单 P1）**：`hostmenu.py` + `render_menu`（p.19/p.21 示例 6+4 项）；MENU 进入/退出 + 还原 panel 变体 caption；4WU/4WD/4WOK/4WL/4WR 菜单语义；键条 11→13（7+6）；Playback/页签/完整表留 P2；新测试 11 → 631；3 张截图；详见 [入口 v34.0](docs/PENTAX-K3II-当前入口-v34.0-2026-12-19.md) / `_analysis/m102_v34_menu.md`。
- **v33.0 forest 配色 + 机身窗标题随面 + addendum 修复（GFX 对标窗口显示第十段）**：`--ui-theme forest`（第 5 套；F9 循环）；标题三面/正面/背面/顶面随面（all 保持原文）；无 prefs 记住文案/merge 旧位置/ gating 单测；测试 619→**620**；2 张 forest 截图；详见 [入口 v33.0](docs/PENTAX-K3II-当前入口-v33.0-2026-12-19.md) / `_analysis/m100_v33_forest_title.md`。
- **v32.0 记住窗口位置 + reviewer-v30 复核修复（GFX 对标窗口显示第九段）**：控制窗 `记住窗口位置` → prefs `positions`；auto 关时重启/重开 `panel.move` 恢复（auto 开仍自动排）；控制窗 587×658；reviewer 1 Major+4 Minor 修：init after350/`_debounced_arrange`/`_delayed_arrange` auto 门控、Float scale/Body set_face 门控、`--no-auto-arrange` 显式优先 prefs、关机身窗 F11 存储路径+F7 提示、open_panel show 失败回滚；测试 613→**619**；详见 [入口 v32.0](docs/PENTAX-K3II-当前入口-v32.0-2026-12-19.md) / `_analysis/m99_v32_positions_reviewfix.md`。
- **v31.0 Control Panel #20 JPEG 像素/品质宿主联动（GFX 对标窗口显示第八段）**：`jpeg_pixels`→A/LV #20 文本（14M/6M/2M）、`jpeg_quality`→BETTER/GOOD 文字（替星）；默认 L+3星/同示例字节不变；C 不映射 jpeg；3 张 PNG；测试 611→**613**；详见 [入口 v31.0](docs/PENTAX-K3II-当前入口-v31.0-2026-12-19.md) / `_analysis/m98_v31_panel_jpeg20.md`。
- **v30.0 自动整理开关 + 全部开/关窗口（GFX 对标窗口显示第七段）**：prefs `auto_arrange`（默认 true）＋ `--no-auto-arrange`＋控制窗 `自动整理：开/关`；`toggle_auto_arrange`、`open_all_panels/close_all_panels`、`收起全部面板↔打开全部面板` 动态文案；Configure/open 门控；隐藏 smoke + v30 四窗 CUA 无叠、controls 498×658 截图；测试 607→**611**；详见 [入口 v30.0](docs/PENTAX-K3II-当前入口-v30.0-2026-12-19.md) / `_analysis/m97_v30_window_actions.md`。
- **v29.0 机身窗单面视图（GFX 对标窗口显示第六段）**：`body_view.py`（all/front/back/top；360/360/420×210 同高；caption/按钮/循环）；`BodyPanel.face`（单面 parts/镜像/肩屏/隐藏提示/face_btn/set_face）；F11（12 行）+`--body-face`+prefs `body_face`；隐藏 smoke、4 张 CUA 截图（front 515×312、back 536×312、top 499×312、all 799×312 四窗无叠）；测试 603→**607**；详见 [入口 v29.0](docs/PENTAX-K3II-当前入口-v29.0-2026-12-19.md) / `_analysis/m96_v29_body_faces.md`。
- **v28.0 宿主窗口偏好持久化（GFX 对标窗口显示第五段）**：`ui_prefs.py`（纯逻辑：sanitize/原子读写）+ `--prefs-file PATH` 读取/保存（ui_theme/body_theme/三面板/float Pin+scale）；TkApp 初始化恢复、状态变化与 close 保存；隐藏 Tk smoke 保存→重启恢复 daylight+studio+三面板+Pin+2×/960×640；真窗只传 prefs 恢复四窗 CUA 无叠 + 3 张截图；测试 596→**603**；详见 [入口 v28.0](docs/PENTAX-K3II-当前入口-v28.0-2026-12-19.md) / `_analysis/m94_m95_v28_ui_prefs.md`。
- **v27.0 Control Panel 宿主联动（GFX 对标窗口显示第四段）**：changed-only 覆盖 A #16 focus/#19 format/#9 HDR、LV #19/#9、C #23 exposure_mode+#2 模式全名/#9 HDR；caption 追加宿主改值格说明；`info` 加 `panel_host_overrides/panel_host_fields`；默认 A/LV/C 像素/金标不变；控制窗拨盘/对焦/拨轮实时联动；4 张动态 PNG `docs/images/k3ii-v27-panel-*.png`；测试 593→**596**；详见 [入口 v27.0](docs/PENTAX-K3II-当前入口-v27.0-2026-12-19.md) / `_analysis/m93_v27_panel_hostsync.md`。
- **v26.0 宿主 UI 配色 + 整理窗口/自适应排布（GFX 对标窗口显示第三段）**：`ui_theme.py` 4 套 UI 配色（origin/daylight/nordic/midnight）× 23 token；`--ui-theme`/F9/控制窗按钮循环，只重着色宿主 Tk 树/Canvas/ttk，PIL 示意屏/body 画布不变；`整理窗口` 工具栏/控制窗/F10 + gap→≥3/margin→≥2 自适应；紧凑快捷键提示让控制窗回到 450×658；主窗 1036×1240；三主题四窗 CUA 无叠；8 张 `docs/images/k3ii-v26-*.png`；测试 585→**593**；详见 [入口 v26.0](docs/PENTAX-K3II-当前入口-v26.0-2026-12-19.md) / `_analysis/m90_m92_v26_ui_theme.md`。
- **v25.0 控制窗 + 宿主快捷键（GFX 对标窗口显示第二段）**：ControlPanel（452×658：8 模式曝光拨盘点击/滚轮/◀▶ 环绕+E-Dial 默认表；对焦 AF.S/AF.C/MF 3 按钮；快捷操作；快捷键提示/边界）+ `keybindings.py` 9 项宿主快捷键（F5 抓一帧/F6 浮屏/F7 机身/F8 控制窗/`[ ]` 前拨轮/`, .` 后拨轮/Ctrl+R，主窗或面板焦点，不向固件发键）+ 参数直设 API；`--controls-window`；排布实测 gap8/margin4、外框 req+2×32，四窗无重叠；截图 `docs/images/k3ii-v25-*.png`；测试 572→**585**；详见 [入口 v25.0](docs/PENTAX-K3II-当前入口-v25.0-2026-12-19.md) / `_analysis/m87_m89_v25_controls_shortcuts.md`。
- **v24.0 窗口显示基础（GFX 对标，宿主）**：`window_layout.py`（三面板状态+`arrange_positions`）；主窗工具栏 `浮动屏幕`/`机身窗` + CLI `--float-monitor`/`--body-window`；浮动窗（1×/2×、Pin、抓一帧、隐藏重开、跟帧）；机身窗（三面矢量+屏/EVF/肩屏镜像+dark/studio+点击 3 个已证实映射）。测试 554→**572**（window_layout 9 + panels 9）；三窗 CUA 截图 `docs/images/k3ii-v24-*.png`；详见 [入口 v24.0](docs/PENTAX-K3II-当前入口-v24.0-2026-12-19.md) / `_analysis/m84_m86_window_display.md`。
- **v23 双拨轮 + 16 参数（宿主演示）**：按键说明框下方新增 **虚拟前/后拨轮**（两只 112×112 轮盘；各自目标 `◀ ▶` 循环 16 项 + `（未指派）`；滚轮/横向拖动每 16px 一格/轮心 r=20 轻点重置/±；默认前→快门速度、后→光圈；E-Dial 默认表：P/Sv/Tv/Av/TAv/M/B/X 自动套前/后目标，帮助末行写明简化边界）；下方 **参数调节** 改用 `ttk.Notebook` 5 组 tab（曝光 5 / 测光·对焦 2 / 色彩·效果 4 / 画质 3 / 驱动·闪光 2），每项 −/+ 或滚轮；`恢复手册示例（全部 16 项）` 同时把拨轮目标套回 P 默认；`套用 E-Dial 模式默认`、`拨轮目标复位`。屏幕只重画 Status / Live View HUD / Info selection 示意值（7 项无独立字段项只在 changed 时顶栏 `host demo` 注记）；**只改宿主示意值，非固件/机内参数**，未调整默认渲染逐字节不变（v23 m78–m83；最新窗口截图 `docs/images/k3ii-realscreen-window-v23.png`，外部真实交互图 `...-user-liveview.png`；554 tests）。
- **v22 窗口可用性**：按键条下方常驻 **按键说明**（当时 11 键逐键作用；v34 起 13 键见下 + 本页无动作项 + 屏幕弧线/拨盘为不可点手册图元）；下方 **参数调节（宿主演示）** 台可点 `−`/`+` 或滚轮调 **快门速度 / 光圈 / ISO / 曝光补偿**，即时重画 Status 屏/Live View HUD/Info selection 示意值；`恢复手册示例` 清空；**只改宿主示意值，非固件/机内参数**，未调整时默认渲染逐字节不变（v22 m77；窗口截图 `docs/images/k3ii-realscreen-window-v22.png`；541 tests）。
- 键条（`--realscreen`，v34 起 **13 键 2 行 7+6**）：第 1 行 AF / S1 半按 / S2 全按 / DISP / MENU / KEY91 / LIVE；第 2 行 PLAY（宿主演示键，非真机 Playback(3)）/ **4WU 上 / 4WD 下** / 4WL 左 / 4WR 右 / 4WOK。**v35.0 P2 菜单**：非 Playback 的 MENU 进宿主演示菜单（A1 起）；根页 4WU/4WD 选条目、**4WL/4WR 切 14 页签（A1–A4→B1→C1→D1–D4→E1–E4 跨类别循环，替代真机 Q/R 的宿主演示）**、4WOK 进 Image Capture Settings 子菜单（4 项可调）或只读组子页/无子项提示；子菜单 4WL/4WR 改 HostParams、4WOK 确认、MENU 取消；只读组子页 4WU/4WD 选子项、其余提示只读；MENU 返回/退出回原页（panel 保留 C/LV 变体）。**Playback 内**：MENU 也进宿主演示菜单（B1 起；退出回原 Playback 页并恢复 movie caption）；DISP 开/关 selection 浮层、4WL/4WR 移高亮（或 Histogram Brightness↔RGB）、4WOK 确认、LIVE 忽略、PLAY 退出回原页。5 类 14 页签目录均是手册印刷 p.20–26/PDF p.22–28 摘录的宿主演示；非真机菜单树/非实时相机设置/非固件像素；旧四屏/Playback 像素不变。详见 [入口 v35.0](docs/PENTAX-K3II-当前入口-v35.0-2026-12-20.md)。
- 实点：m51 真鼠标验证 DISP 三态 + LIVE 进出回原页（LIVE 首击一次异常已如实记；后 4 次成功，camera 15 次点击全过）；m52 折行、m53 Status 打磨后页 sha 有变（探针现算）。m56 审查修正：`STATUS_LIST_ONLY` 3 项/23 项、`wrap_label` 字体回退像素守护、LIVE 竖线右移不穿 `+1.7EV`。**m59（v19.0）**：补 #3/#21/#24 近似图形 → **26/26**、`STATUS_LIST_ONLY = ()`；#11 改对角 ± 方框；pixel guard；测试 518→**519**（status sha `efca484d9370`、select `714bd8c72b58`；见 [m59 报告](_analysis/m59_status_icons.md)）。**m60（v19.0）**：Playback 组（上文表；PLAY 宿主演示键 + 5 项 selection + Histogram Brightness/RGB + Standard/None + Detailed stub；回放画面皆占位）；测试 519→**525**；新图 `docs/images/k3ii-realscreen-pb-*.png` + `k3ii-realscreen-playback.png`；`k3ii-realscreen-window.png` 更新为 11 键（`9847f01570b0`）；见 [m60 报告](_analysis/m60_playback.md)。**m61（v19.0）**：Detailed Still 两页（p1 1–38 + Page 2 43–50 = 46 项；`DETAILED_ITEMS` 50 原文 golden；4WL/4WR 翻页；`fields_drawn=46, fields_total=50`；Movies 28 项仍 m62）；测试 525→**528**；新图 `k3ii-realscreen-pb-detail-p1.png`（`c671b4042398`）/`-p2.png`（`8aeb86f6971b`）+ 合图更新（`404815991fd1`）；见 [m61 报告](_analysis/m61_detailed_still.md)。**m62（v19.0）**：Detailed Movies 28 项（`render_pb_detail_movie()`）+ KEY91 仅 Detailed 页切 Still/Movies 宿主示例；并集 50 闭环（Still 46 + Movies 28，`DETAILED_ITEMS` 50 golden）；测试 528→**530**；新图 `k3ii-realscreen-pb-detail-movie.png`（`9d1aaa014981`）+ 合图 `0a2d0bfd09bd`；见 [m62 报告](_analysis/m62_detailed_movies.md)。
- 合成预览（4 屏；`_analysis/m54_refresh_realscreen_previews.py` 生成；宿主绘制示意，非固件像素/非真机截图）：

![route A four screens](docs/images/k3ii-realscreen-four.png)

**Playback 组（m60/m61/m62）预览**（宿主绘制示意；回放画面为占位、数值为手册示例、直方图为示意柱；Detailed Still p1/p2 已由 m61 替换 stub）：

![route A playback group](docs/images/k3ii-realscreen-playback.png)

- 单图：`docs/images/k3ii-realscreen-{status,panel,select,liveview}.png`。
- 真窗口截图（`run_ui.py --realscreen --screenshot docs/images/k3ii-realscreen-window.png`，798×540 客户区，含 caption 与键条 LIVE；m55）：

  ![route A real window](docs/images/k3ii-realscreen-window.png)
- 报告：`_analysis/m48_routea_corrections.md`（数据/文案）、`_analysis/m49_info_select_screen.md`（第三屏）、`_analysis/m50_liveview_screen.md`（Live View）、`_analysis/m52_panel_wrap.md` / `_analysis/m53_status_polish.md`（打磨）、`_analysis/m51_click_evidence.md`（实点）。

---

## 1. 这个工作区是什么

把"在 PC 上跑宾得原厂固件"这条路线的**一手取证产物**集中到一个目录里，作为后续设计与实作的起点。

- **不是**"宾得风格 UI 模拟器"
- **不是**改固件 / 刷机 / CFW 工具
- **是**：零固件补丁，用软件重建固件周围的 SoC 外设与机身

入口文档（根目录 + `docs/`）：

| 文件 | 作用 |
|---|---|
| `PENTAX-模拟器-项目认知基线.md` | 事实基线（本目录所有结论的出处）。**未改动原文**；新发现的勘误见 §5 |
| `PENTAX-模拟器-新对话启动Prompt.md` | 新对话的启动指令（证据分级、硬性约束、推进顺序） |
| `README.md` | 本文件：目录约定 + 运行方式 + 已复核结论速查 |
| `docs/PENTAX-机身选型评估-2026-11-27.md` | 机身选型评估存档（四机型横向取证；含未验证事项清单） |
| `docs/PENTAX-四机型工程量评估-2026-11-27.md` | 工程量与困难评估（目标＝载入→运行→菜单→按键；含人月区间与风险判据） |
| `docs/PENTAX-四机型对比-2026-11-27.md` | 四机型逐维度对比记录（身份/容器/平台/规模/外设面/复用度/工程量） |
| `docs/PENTAX-K3II-实现计划-v0.1.md` | K-3 II 实现计划（P0–P8 阶段、验收判据、里程碑与 kill criteria）+ GFX 经验借鉴 |
| `docs/PENTAX-K3II-步骤细化-v0.2.md` | K-3 II 步骤细化 v0.2（复位路径逐条实测、工程骨架、8 周计划） |
| `docs/PENTAX-K3II-计划-v0.3.md` | 计划 v0.3（技术栈拍板、向量表实测、W1 代码级设计、取证冲刺） |
| `docs/PENTAX-K3II-推进报告-v0.4.md` | Step 1–8 执行结果、5 条错误认知修正、7 条具名假设、4 处死胡同 |
| `docs/PENTAX-K3II-Step4-5-进展-v0.5.md` | Step 5 达成（中断链路验收四条）、Step 4 卡点收敛到一次 svc #6 |
| `docs/PENTAX-K3II-计划-v0.6.md` | **当前计划**：P4 拆成 4a/4b/4c、每阶段补进入条件与退路、重排推进顺序 |
| `docs/PENTAX-K3II-WFI与空闲-v0.7.md` | 固件进入 WFI 空闲、WFI 三条语义、串口输出从 6 涨到 57 字符 |
| `docs/PENTAX-K3II-空闲态分析-2026-11-28.md` | 空闲循环结构、零就绪任务实测、中断返回帧分析 |
| `docs/PENTAX-K3II-中断与定时器-2026-11-28.md` | 两次读表的更正、定时器配置块 0x02153550、中断号 27/29/30 |
| `docs/PENTAX-K3II-M3可行性评估-2026-11-28.md` | M3 首帧可行性、显示/存储取证汇总、三处地址归属更正 |
| `docs/PENTAX-K3II-本轮小结-2026-11-28.md` | **最新**：本窗口全部硬结论与下一步 |

---

## 2. 目录约定（重要：为什么保留 `_research/`）

```
pentax/
├─ PENTAX-模拟器-项目认知基线.md
├─ PENTAX-模拟器-新对话启动Prompt.md
├─ README.md
├─ docs/
│  └─ （评估与计划文档）
├─ k3ii/                ← 实现（Python + Unicorn）
│  ├─ firmware/          容器解码与校验
│  ├─ bus/               地址空间 / 访问日记 / 惰性 RAM / 设备路由
│  ├─ board/             板级地址映射（JSON，带 evidence）+ 设备装配
│  ├─ devices/           时钟、DDR、USIO 串口、通用影子块
│  ├─ engine/            ARM 执行器（Cortex-A9）+ 异常进入 + 停机诊断
│  └─ cli/               probe / run / journal / audit / intmap
├─ tests/               ← 回归基线（24 个，pytest）
├─ _analysis/           ← 本轮取证工具与报告
└─ _research/            ← 取证归档（结构、文件名与原件一致）
   ├─ k3ii_fw/fwdc230b.bin     K-3 II v1.12 官方原件（Gen-1 容器）
   ├─ px_fw/fwdc224b.bin       645Z   v1.30 官方原件（Gen-1 容器）
   ├─ k1ii_fw/  k3iii_fw/      K-1 II / K-3 III 官方包（Gen-2 容器）
   ├─ k1II_ext/ k3III_ext/     上者的解包产物（fwdc240b.bin / fwdc233b.bin）
   ├─ k3ii_decoded.bin         K-3 II 解码后 16 MiB 镜像
   ├─ p645z_decoded.bin        645Z   解码后 32 MiB 镜像
   ├─ k3dec/inventory.json     解码清单（含 sha256、首 8 字、头部字段）
   ├─ gen2_probe.mjs           四机型容器横向探针（评估存档的复现脚本）
   ├─ k3*.cjs  px*.cjs  *.py   取证脚本
   ├─ ep_*.md  ep_*.py  ep_*.txt  社区资料（evilpunisher78/pentax-k3ii-mod）
   └─ *.md  *.html             阶段报告与抓取到的规格页
```

**`_research/` 这个名字和内部结构是刻意保留的**，不是没整理：

1. 所有脚本内部用**相对路径**（`_research/k3ii_decoded.bin`、`_research/px_fw/fwdc224b.bin`…）。保持结构 → 在本目录下可直接运行，无需改一行代码。
2. 基线文档 §8「现成资源」表里写的路径（`_research/k3ii_fw/fwdc230b.bin` 等）**在本目录下依然成立**，文档不用改。

### 运行方式

```powershell
cd F:\gfx100s-emulator\pentax
node _research/k3boot.cjs        # cwd 必须是本目录，脚本才找得到 _research/
```

> 原件在 `F:\gfx100s-emulator\_research\`，**本次复制后未改动原件**。
> 校验：101 个文件逐一 sha256 比对一致。

---

## 3. 证据分级（全文强制）

| 标签 | 含义 |
|---|---|
| **【实测】** | 有代码/日志/字节支撑，可复现 |
| **【实测·本次复核】** | 在本工作区里重新跑过，独立于原始记录再确认过一次 |
| **【社区】** | 来自公开仓库/文档，**我们未独立复核** |
| **【推断】** | 由事实推出，未经证实 |
| **【未知】** | 目前没有任何可靠信息 |

规则：任何寄存器地址、位域、时序、协议字段，**没有依据一律写【未知】**，并说明怎么才能查出来。

---

## 4. 已复核结论速查

### 4.1 工件身份（sha256，便于核对是否被改动）

| 文件 | 大小 | SHA-256 |
|---|---|---|
| `_research/k3ii_fw/fwdc230b.bin` | 16,838,656 B | `a33485f351019960192891ef69ddc5d4904ef9e298671d9d9955679e4c901a9a` |
| `_research/px_fw/fwdc224b.bin` | 33,615,872 B | `3ae2a833d543e54295532cb617c6884a3257d94049722d1972260b370ad41d64` |
| `_research/k3ii_decoded.bin` | 16,838,656 B | `1b87bf35b290e4b4e8910beb4055c34f97504b65e249ad65e5ccc0402bd14cfc` |
| `_research/p645z_decoded.bin` | 33,615,872 B | `19ce7bf2a138581e0afe6eed7889e329cfe493a123919e0315fa1440077083dd` |

### 4.2 独立复核通过的事实

| 事实 | 强度 |
|---|---|
| 三段 XOR（0x80 字节块 / 32 位小端）可**逐字节复现**两个机型解码后的镜像 | 【实测·本次复核】 |
| 校验律：主镜像区 32 位**小端**字和 = 0；副镜像区 32 位**大端**字和 = 0（K-3 II 与 645Z 都成立） | 【实测·本次复核】 |
| CPU = Cortex-A9 级：`0x20C = ee100f10`（读 MIDR）→ `0x448 = 0x0000FFF0` / `0x44C = 0x0000C090`（part 0xC09） | 【实测·本次复核】 |
| 装载基址 `0x02000000`，复位入口 `0x02000200`（向量表第 8 字 = `0x02000200`） | 【实测·本次复核】 |
| **645Z 同基址、同入口**，且与 K-3 II 前 `0x24` 字节逐字节相同 | 【实测·本次复核】← 基线未记载 |
| 主镜像未压缩：熵 7.93 → 5.76（K-3 II 主镜像） | 【实测·本次复核】 |

### 4.3 一个直接可用的自检 oracle

**校验律可以当解码器/重打包工具的正确性判据**：任何实现只要两个和不为 0，就是错的。

案例（本次实测）：副镜像的块偏移若误用**绝对文件偏移**而非**相对副头基址**的偏移，副镜像大端字和 = `0xfffebb36` ≠ 0 → 一条命令即可判定，无需人工看代码。

---

## 5. 对基线文档的勘误（原文未改，此处记录）

| # | 基线原文 | 实测 | 影响 |
|---|---|---|---|
| 1 | §2.2 "每块 `word[k] ^= (key[k] - block_offset)`"，未定义 `block_offset` 的坐标系 | 第三段（副镜像）必须用**相对副头基址**的偏移；用绝对偏移会解错。IV 就是副头前 16 字节 ASCII `"OIOSMUON"` | 照抄会写错解码器（校验律能立刻抓到） |
| 2 | §2.1 版本串在 `0x15A` | 实际在 **`0x15C`**（`0x14E` 起是 13 字节型号串 + 1 字节 NUL） | 取字段会少 2 字节 |
| 3 | §2.6 `0xD0002000`(GPIO) 命中 21 次 | 对齐扫描 `[0, 0x1000000)` 得 **22** 次 | 仅计数口径差异，结论不变 |
| 4 | §2.6 `0xC3000000`(USB,【社区】) | 在 K-3 II 主镜像中对齐命中 **0** 次 | 该条在 K-3 II 上**无支撑**，需复核来源 |
| 5 | §5 未记 645Z 的装载基址 | 与 K-3 II 相同：`0x02000000` / `0x02000200` | 645Z 与 K-3 II 是同一启动约定 |

> 附：`0xFFF50000`（IPCU）在 K-3 II 主镜像里对齐命中 **17** 次 → 可把"字面量确实存在"从【社区】升为【实测】，但"它是 IPCU"仍为【社区】。
> 注意：**字面量出现 ≠ 它是地址**（`0xC0000000` 这类整值易误命中）。

---

## 6. 未复制进来的文件（及其原因）

| 原路径 | 原因 |
|---|---|
| `_research/flash.bin`、`fflz.cjs`、`dat1-4.cjs`、`kern.cjs`、`os*.cjs`、`chk.cjs`、`loc.cjs`、`merge.cjs`、`api*.cjs`、`pwr.cjs`、`cmp.json`、`commits.json`、`gh_*.json`、`fwversions.json`、`emureadme.md`、`fformat.md`、`fftools.md`、`README.md`、`cameras.md`、`cat.md`、`pi.md`、`xp4board.md` | 全部属于 **GFX100S（富士）** 路线：平台完全不同（SPX4 / ThreadX / XOR-0xFF + FFLZ / LENSCOM），代码**不可复用**。方法论已由基线文档 §3 提炼，无需带原件 |
| `_research/fwdc230b.bin`（根目录那份） | 与 `k3ii_fw/fwdc230b.bin` **sha256 相同**，重复件 |
| `_research/k3dec/decoded.bin` | 与 `k3ii_decoded.bin` **sha256 相同**，重复件（`inventory.json` 已复制） |
| `gfx100s-emulator-main/`、`gfxrun/`、`latest/`、`_bundle/`、`gfx100s-emulator-windows-x86_64/` | GFX100S 源码/发行包，与本项目无关 |

> `ep_flash_readme.txt`（真机刷写日志）与 `ep_apply_patch_head.py`（改机固件补丁工具）**已复制但仅供取证参照**：
> 它们是基线 §2.3「真机验证闭环」这一条【社区】结论的出处。
> **本项目不产出、不维护、也不再分发这两类材料**；不提供刷机工具、不做 CFW、不做真机操作指南。

---

## 7. 下一步（待拍板，不在本文件里预设）

1. 目标机身选型（K-3 II / 645Z / K-1 II / K-3 III）
2. 三个低成本判据实验：K-1 II 是否同平台、K-3 III 是否自带 device tree、DSP 是否 boot gate
3. 基线 §6 的 8 个待决问题逐项拍板


---

## 9. 快速开始（P0 已可用）

环境：Python 3.13 + unicorn 2.1.4（本机已装）。工作目录必须是本目录。

    cd F:\gfx100s-emulator\pentax
    py -m k3ii.cli.probe decode _research/k3ii_fw/fwdc230b.bin --out _analysis/p0_image.bin
    py -m k3ii.cli.probe verify _analysis/p0_image.bin
    py -m k3ii.cli.run --image _research/k3ii_decoded.bin --mode discovery --max-ins 200000 --journal _analysis/p0.jsonl
    py -m k3ii.cli.journal summary _analysis/p0.jsonl

预期：decode 的 sha256 应为 1b87bf35b290e4b4e8910beb4055c34f97504b65e249ad65e5ccc0402bd14cfc；
strict 模式当前可跑到 10,000,000 条指令且零未建模访问（看 stats.cpsr_fixes 应 > 0）。

### 执行器（Unicorn）已知缺陷与工作区

| # | 缺陷 | 后果 | 工作区 |
|---|---|---|---|
| 1 | 默认 CPU 是 A15（MIDR 0x412FC0F1），固件门禁要 0xC090 | 静默走进第二核等待路径并自旋 | 显式 ctl_set_cpu_model(A9) |
| 2 | **Cortex-A9/A8 的 msr cpsr_c 不清 F 位**（A15/A7 正常） | T-Kernel 内存分配恒返回 E_CTX → NULL 解引用 → 降级循环 | k3ii/engine/cpsr.py（198 个站点静态扫描 + 延迟回写，自校验） |
| 3 | 异常钩子里把 PC 指向 0x00000000 页会取指失败 | 误报 prefetch abort | 向量表在 Python 里按指令语义解析 |
| 4 | UC_HOOK_MEM_READ 的 value 参数对读恒为 0 | 诊断工具会把一切判成「值恒定」 | 钩子里自己回读内存 |
| 5 | 在 UC_HOOK_CODE 里改 PC 无效 | 模式切了但没真跳，机器被搅乱 | run() 分块执行，异常进入放在钩子外 |

缺陷 2 是影响最大的一条：它一度让整个 P4a 卡了整整一轮。tests/test_cpsr.py 里有一条哨兵测试，
Unicorn 哪天修好了它会失败，提醒我们删掉这个工作区。

### 自己造成的缺陷（同样要记）

| # | 缺陷 | 后果 | 修正 |
|---|---|---|---|
| S1 | cpsr.py 的 MSR 识别掩码用的是 0x0FB0FFF0，**不检查 bit22**（CPSR/SPSR 选择位） | msr spsr_* 被当成 msr cpsr_*，修正逻辑把 SPSR 的值写进 CPSR，**直接改掉处理器模式** → 中断返回跳飞、boot 变短、冒出假的 DSP 异常消息 | 掩码改 0x0FF0FFF0，区分 0x0120F000 / 0x0160F000，对 spsr 形态不做 CPSR 修正 |
| S2 | 中断按「边沿」建模：只在周期整数点那一条指令上试探 CPSR.I | 固件空闲循环留给 I=0 的窗口只有 1 条指令（0x02151A30 清、0x02151A34 立刻置），于是每个 tick 都在 I=1 那一刻被试探、被静默丢掉：20,000,000 条指令 193 次 tick 只进过 20 次 | 加挂起位 _pending_irq：线一旦拉高就保持，任何一条指令之前只要 I=0 立刻取走 |

修正后：定时器 tick 从「只成功 1 次就跳飞」变成「**22 次全部正确投递与返回**」。
这条教训写在 docs/PENTAX-K3II-中断与定时器-2026-11-28.md 第 9 节：
**自己写的语义修正，每次都要问一句「会不会打到不该打的地方」。**
