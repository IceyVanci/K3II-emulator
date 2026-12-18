# PENTAX K-3 II 固件模拟器 · 收口 v29.0（2026-12-19 凌晨场 · GFX 对标窗口显示：机身窗单面视图）

> 触发：用户 2026-12-19 02:23 指令（对标 GFX 的窗口显示功能；不做图像后处理等复杂流程；持续到 11:30、不早停）。goal `goal-1618a6f4-6c72-4dc7-bd33-dab45bc43398`（rev3；objective=v23 收口 + v24+ 窗口显示至 11:30）。
> 计划 [自主长程计划 v24.0](PENTAX-K3II-自主长程计划-v24.0-2026-12-19.md)；记录 [自主推进 v24.0](PENTAX-K3II-自主推进-v24.0-2026-12-19.md)；入口 [v29.0](PENTAX-K3II-当前入口-v29.0-2026-12-19.md)；报告 `_analysis/m96_v29_body_faces.md`；上一段 [收口 v28.0](PENTAX-K3II-收口-v28.0-2026-12-19.md)（`edc6b50`；603 tests）。

## 0. 一句话

机身窗新增面视图（全部/正面/背面/顶面）：`面：…` 按钮、F11、`--body-face`、偏好 `body_face`；单面仅画该面矢量的等比居中（正/背 360×210、顶 420×210、同高 210；parts 49→14/17/18），背屏/EVF 仅背面或全部，肩屏仅顶面或全部，正面无镜像；caption 单面说明、映射提示在单面隐藏保持窄窗；窗口高仍 312，不破坏三面板右列；F11 未开机身窗时存 `app.body_face` 并提示 F7。测试 603→**607**（+4）；隐藏 smoke + 4 张真实 CUA 截图（all 四窗 + front/back/top）。全为宿主三面矢量单面查看，非六面/非贴图/不放大。

## 1. 交付

- 新 `k3ii/ui/body_view.py`：`BODY_FACE_ORDER/LABELS/BUTTON_TEXT/CANVAS`、`normalize_body_face`、`next_body_face`、`face_button_text`、`face_caption`（all==v24 原文；单面分别注明无/有镜像）。
- `panels.BodyPanel`：`face` 状态来自 `app.body_face`；`face_btn`/`hint_label`；`_draw` 单面用 `body_parts+scale_parts`（6px padding）；`_last_capture` 重放重建镜像；`set_face/cycle_face/_on_face`；`_build/_draw/_draw` caption、按钮、hint、画布尺寸随面切换；单面隐藏 hint；`app.body_face` 同步；保存偏好。
- `app.py`：`TkApp(..., body_face="all")`；prefs 恢复 `body_face`；snapshot 含 `body_face`；`_cycle_body_face`（有 panel→panel.cycle_face；无→存/提示/保存）；`_run_shortcut` F11。
- `keybindings.py`：12 行 + `compact_hint` 加 F11；`realscreen` 帮助行加 F11；`ui_prefs.py` body_face 默认/校验/回退；`run_ui.py --body-face`；`--prefs-file` body_face 优先。

## 2. 证据

- 隐藏 smoke `_analysis/refs/v29_face_smoke.py`：all(640×210,49 parts,lcd1,evf1,shoulder2)→front(360×210,14,0,0,0)→back(360×210,17,1,1,0)→top(420×210,18,0,0,2)→all；F11、front.release 点击(→S1,pending)、无面板 F11 状态提示、重开取存储面、set_face back 后 prefs=back、重启恢复 back/360×210/镜像；全通过。
- CUA 截图 4 张：`k3ii-v29-body-all-four-windows.png`（799×312，`86F9C4B3…859E`）、`k3ii-v29-body-front-face.png`（515×312，`89D1FD15…7940`）、`k3ii-v29-body-back-face.png`（536×312，`3E9A8A18…9700`）、`k3ii-v29-body-top-face.png`（499×312，`B769865E…AD3F`）。
- 实测 bounds：all 四窗 main(241,193,1036,1240) float(1291,10,515,440) body(1291,458,799,312) controls(1291,778,452,658) 无叠 bottom1436；front body(1213,187,515,312)/main(163,156)；back body(1395,224,536,312)/main(345,193)；top body(1369,224,499,312)/main(319,193)。

## 3. 验证

| 项 | 结果 | 证据 |
|---|---|---|
| collect / 源 def | **607** / **593**（v28 603/589 +4） | 本轮实测 |
| focused | **117 passed**（realscreen31+panel_hostsync3+hostparams10+hostdials10+window_layout9+panels11+keybindings5+controls_widgets4+controls_panel2+matrix_keys10+keylabels5+ui_theme3+ui_theme_app3+ui_prefs4+ui_prefs_app4+body_view3 = 117） | 本轮实测 |
| 无字体 focused | **112 passed, 5 skipped** | 本轮实测 |
| 新增/更新测试 | `test_ui_body_view.py` 3（新）；`test_ui_ui_prefs.py` 4；`test_ui_ui_prefs_app.py` 4（+1）；`test_ui_keybindings.py` 5 | 报告 §3 |
| 隐藏 Tk smoke | `v29_face_smoke.py` 通过 | `_analysis/refs/`（ignored） |
| 真窗 CUA | all 四窗无叠；front/back/top 单面窗 312 高；4 张截图 | CUA `getWindows/getScreenshot` |
| 全量 gate（607） | **607 passed, 0 skipped, 1 warning in 404.25 s**（pytest 405.1 / verify_all 21.7 / verify_lv 12.3 / consistency 1.1）；四项 **440.1 s**；**AV 148**；wrapper **exit 0**（04:55:17–05:02:37 本机） | `_analysis/m96_gate_full_607.txt` |
| verify_evening | **exit 0 / 全部通过**（9 段 16 项 OK；最终 05:05:37 本机） | `_analysis/m96_verify_evening.txt` |
| selfcheck / demo | `--selfcheck` **exit 0、自检结果全部通过**（4 源 OK）；`run_demo.py --fast` **exit 0** | `_analysis/m96_selfcheck.txt`、`m96_demo_fast.txt` |
| 文档门禁 | doc audit 162/162/0；consistency 全部一致（最终复跑 06:1x） | 本轮实测 |
| clean-clone | HEAD `40f70bd`：**zip 8,608,263 B；初始 3976 = tracked 3974 + 2**；collect **607**（1.89 s）；selfcheck 全部通过（exit 0，3.5 s）；focused **117 passed**（exit 0，7.0 s）；`--fast` **39.7 s** 四项 OK（pytest SKIP，39.5 s）；demo `--fast` exit 0；副本 `F:\gfx100s-emulator\_audit_cleanclone_v29_final` | `_analysis/m96_clean_clone_v29_final.md` |

## 4. 诚实边界 / 未做

1. 单面是已有三面矢量的隔离查看：非 GFX 六面、非独立每面窗口、非贴图、无放大（面仍约 198px 高）无新增细节；背屏/EVF 仅背面或全部，肩屏仅顶面或全部，正面无镜像（caption 明示）。
2. 单面隐藏 toolbar 映射提示以收窄窗口；映射仍为 back.menu→MENU、back.af→AF、front.release→S1，其它不猜；单面仅该面可点。
3. 单面同高 210 保窗口高 312；宽度由 caption 自然宽 499–536；all 宽 799（工具条面按钮）；实测 4 窗/2 窗在 2560×1440 正常；更小屏/极端任务栏只靠现有自适应/兜底，未穷举。
4. `body_face` 存偏好 JSON；旧 prefs 无该字段→all；`--prefs-file` 的 body_face 优先于 `--body-face`；F11 仅改机身窗显示面，不改其它窗口/参数。
5. 未改引擎/镜像/检查点；无图像后处理/光学/音频/六面/语言；未跑 soak。

## 5. 文件地图

- 代码：`k3ii/ui/body_view.py`（新）、`k3ii/ui/panels.py`、`k3ii/ui/app.py`、`k3ii/ui/keybindings.py`、`k3ii/ui/ui_prefs.py`、`k3ii/ui/realscreen.py`、`run_ui.py`；测试：`tests/test_ui_body_view.py`（新）、`tests/test_ui_keybindings.py`、`tests/test_ui_ui_prefs.py`、`tests/test_ui_ui_prefs_app.py`。
- 报告/截图：`_analysis/m96_v29_body_faces.md`；`docs/images/k3ii-v29-body-*.png`（4 张）；日志 `m96_*`。
- 文档：本文件、`docs/PENTAX-K3II-当前入口-v29.0-2026-12-19.md`、推进记录/计划 §9、README/审计。
