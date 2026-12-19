# m103 · v34.0 只读复核（realscreen MENU 宿主演示菜单 P1）

> 复核时间：2026-12-19 14:25–14:36（Asia/Shanghai）。对象：HEAD `1ae1ef8`（v34.0），对照 `3d26ef1`（v33 收口）；`git show --stat 1ae1ef8` / `git diff 3d26ef1 1ae1ef8`。只读；唯一写入本文件。
> 我跑了 v34 相关 5 个测试文件 **62 passed**、`--collect-only` **631**（73 文件合计）；用纯逻辑 BFS 对 `RealStatusSource` 做了 20 万状态 / 142 万次按键转移的 caption/退出还原不变量检查（0 违反）。未跑全量 gate（读 `_analysis/m103_gate_full_631.txt` 确认 631 passed / 387.51 s / 四项 423.1 s / exit 0）。

## 0. 结论

- **最终复核通过：无 Blocker、无 Major。** v34 的 MENU 修复链路可达、状态机/退出还原/caption 正确；13 键布局与截图一致；非菜单页默认渲染与既有行为无回归；诚实边界明确（宿主演示菜单/非真机菜单树/非完整菜单表/非固件像素）。
- **1 个 Minor（仅文档/--help 滞后）**：`run_ui.py:11` 的 docstring 与 `run_ui.py:113` 的 `--realscreen` argparse help 仍写『11 键 2 行』『m60 键条 11 键 2 行…』，未提 v34 的 13 键 / MENU 菜单。入口/收口/报告/README 均已更新，故只是 `--help` 文案偶发不一致；不改代码行为。
- 另有 2 个 Nit（见 §4）：`_on_direct_without_fold` 新 try/except 吞掉 handler 异常只显示『本页无界面动作』；`tests/test_ui_realscreen.py:1212` BFS 的 attrs 未含 `_before_menu`/`_menu`（我的独立 BFS 已覆盖且 0 违反）。

## 1. 根因与主链路（确认修复成立）

- **根因对**：`RealStatusSource.handle_key` 旧版没有 KEY90 分支（status/panel/select/liveview 全返回 False）；旧图例写『MENU 仅固件键』；`REALSCREEN_KEY_ORDER` 只有 11 键没有 4WU/4WD。
- **KEY90 可达性**：主窗 MENU 走 `_press_key('KEY90')`→非 MATRIX、非 DIRECT_KEY_MODES→`_on_direct_without_fold`→`screen.handle_key('KEY90')`；机身窗 `back.menu`→`key_for_body_part`→`_press_key('KEY90')` 同一路径。`handle_key` 在 `page != pb_*` 时 `_before_menu=self.page; _menu=HostMenuModel(); page='menu'; caption=CAPTION_MENU`（realscreen.py `handle_key`）。
- **菜单键**（`_handle_menu_key`）：4WU/4WD → `m.move(∓1)`（root 6 项 / sub 4 项循环）；4WOK → `m.enter()`（root capture→submenu；其它 5 行→notice 留 root；sub→confirm 回 root）；4WL/4WR 仅 sub 层 `m.adjust(host_params, ±1)`（format/jpeg_pixels/jpeg_quality；RAW 行只提示）；KEY90 在 sub→cancel 回 root、root→exit 回 `_before_menu`。其它键（DISP/LIVE/PLAY/AF/S1/S2/KEY91）在 menu 页返回 False。
- **4WU/4WD 点击路径**：属 `MATRIX_LABELS` → `_press_key` → `bridge.tap_matrix` 固件采样 → `_on_matrix_tap` 需 `press_ok and release_ok` 才 `handle_key`。真实固件路径与既有 4WL/4WR/4WOK 一致（隐藏 smoke 用 fake bridge 返回 press/release=1；**我无法在本机验证真固件采样**，见 §5）。
- **退出还原**：`_handle_menu_key` KEY90 exit 设 `page=_before_menu` 且 `caption = PANEL_CAPTIONS[panel_variant] if page=='panel' else CAPTIONS[page]`；panel 变体、liveview 的 `_before_live` 均未被菜单改动。我实测 panel C→menu→exit：page/panel_variant=C、caption==CAPTION_PANEL_C；随后 `capture()` 会按当前 HostParams 用 `panel_host_caption` 重算（panel A 改 jpeg_pixels 后退出+capture：caption 含『宿主改值格』、fields={'jpeg_pixels':20}）。select/liveview 进/出也正确；Playback 内 KEY90 保持 False。
- **HostParams/信息字段**：子菜单 4WL/4WR 走 `host_params.step`（端点 clamp，不环绕，notice 显示当前值）；`info` 增 `menu_layer/root_selected/sub_selected/root_item/sub_item/notice/menu_kind='host_demo_menu'/menu_scope/root_values/submenu_values`；`info['source']` 含 p.19/p.21；`CAPTION_MENU`/`CAPTIONS['menu']`/`SOURCES['menu']` 均含『宿主演示/非真机菜单树/非固件像素』。
- **BFS 不变量（独立脚本）**：对 13 键×可达状态（含 `_before_menu`、menu layer/index/notice、3 个 HostParams index）BFS：20 万状态、1,424,696 次转移，检查 ① page=='menu' caption==CAPTION_MENU、② panel caption∈{base, base+host 改值格}、③ 其它页 caption 对应常量（pb_detail 按 kind）、④ 进 menu 时 `_before_menu==原 page`、⑤ 离 menu 时 page==_before_menu → **bad=0, restored=26115**。

## 2. 界面 / 13 键 / 截图

- `keylabels.REALSCREEN_KEY_ORDER` 13 键 = KEY_ORDER + LIVE,PLAY,4WU,4WD,4WL,4WR,4WOK；`app._draw_keys:451` `cols = 7 if len(order)>12 else min(len(order), len(KEY_ORDER))` → realscreen 7+6（fwmenu 11 仍 6+5）。`_on_direct_without_fold` 改为先 `handle_key` 再按结果给『宿主界面动作…』/『本页无界面动作』；DISP/LIVE/PLAY 等旧键仍走原路径。
- 读 `docs/images/k3ii-v34-realscreen-13keys-status.png`（1036×1308，sha `AC9EEC97…B97D8` 与文档一致）：第一行 AF/S1 半按/S2 全按/DISP/MENU/KEY91/LIVE，第二行 PLAY/4WU 上/4WD 下/4WL 左/4WR 右/4WOK，均完整无截断；主窗 1308 高（图例多 68px）在 1440 内。
- 读 `k3ii-v34-menu-root.png`（1003×1308，sha `6178AB5C…D99B`）：6 行根页、选中 Memory Card Options、Image Capture Settings 带 ▶ 与 `RAW 24M`、脚注『host demo menu · … · not firmware pixels · not real menu tree』；`k3ii-v34-menu-submenu.png`（1003×1325，sha `B2D0B486…0B18F`）：Image Capture Settings 4 行，JPEG Recorded Pixels 选中 14M、notice `JPEG Recorded Pixels: 14M`、MENU Cancel / 4WOK OK。画面与 `hostmenu.py`/`render_menu` 一致；根页 HDR Capture 显示 `HDR AUTO`（跟 HostParams.filter 默认，而手册示例 OFF）——`root_values(host_params)` 与 m102 §1.1 已明确写 `hdr=filter`，测试亦断言，属有意口径而非矛盾。

## 3. 非菜单页/既有路径回归 & 文档诚实边界

- v34 diff 未改任何既有 `render_status/render_panel*/render_liveview/render_pb_*` 的绘制代码（只加 `render_menu`/常量/分支）；`test_ui_realscreen.py` 的既有像素/金标测试在定向 62 passed 中全过；BFS 亦确认菜单进出后回 status 像素/哈希一致（`efca484d…` 往返）。13 键只影响 `_draw_keys` 与 help 文案，不改 `DIRECT_KEY_MODES`/固件采样语义。
- **诚实边界没有过度宣称**：README 顶部/入口/收口/m102 均写『宿主演示菜单 P1；手册印刷 p.19/PDF p.21 顶部 6+4 示例；非真机菜单树/非完整菜单表（p.22–28 未录）/非固件像素；Playback/页签/其它子页 P2』；明确『只改 HostParams，不改固件/镜像/检查点/引擎』。
- **输入证据口径诚实**：m102 §3 / 收口 §4.4 写『CUA 实际系统点击尝试返回 timeout（未重放；未把该次输入当作证据）』『点击路径由隐藏 Tk _on_key_click 实测；真实鼠标请用户手点』；另 lead 告知可见 Tk `event_generate('<Button-1>')` on mapped key_canvas 已实测 MENU/4WD/4WOK/4WR 全链路通过（非系统鼠标），也未冒充真实鼠标。没有把隐藏 `.invoke()`/`_on_key_click` 说成系统输入。
- 文档数字与日志一致：`m103_gate_full_631.txt` = 631 passed / 387.51 s / verify+lv+consistency 423.1 s / exit 0；`--collect-only` 我复核 631。v34 收口 `__DOCGATE__/__CLEANCLONE__` 占位在复核时仍在（lead 称 clean-clone 已过，待填）；`最终验收` 的 `__V34CLEAN__/__V34DOCS__` 同。属正在收口，不作 finding。

## 4. 发现（按等级）

### Minor · `run_ui.py --help` / docstring 仍描述旧 11 键，未提 v34 MENU 菜单
- `run_ui.py:11`：`python run_ui.py --realscreen ...；11 键 2 行；...`；`run_ui.py:113`：`--realscreen` 的 argparse help 仍为『…m60 键条 11 键 2 行：加 PLAY…+4WL/4WR/4WOK → Playback 组…』，未提 13 键、4WU/4WD、MENU 宿主菜单（而 `run_ui.py:224-228` 的 mode 运行文案和 README/入口/收口都已更新）。
- 复现：读 `run_ui.py:11,113`，或 `python run_ui.py --help` 的 `--realscreen` 段。影响仅文档/帮助文案（用户照 `--help` 看不到新 MENU 入口）。建议用 v34 的 13 键/MENU 描述替换或追加注记。

### Nit
- `k3ii/ui/app.py:1557-1561`：`_on_direct_without_fold` 新 `try: handled=bool(handler(name)) except Exception: handled=False` 把 handler 的异常静默为『本页无界面动作』，会掩盖回归；建议至少 `_set_status('…回调失败…')`/记 traceback（既有功能不依赖）。
- `tests/test_ui_realscreen.py:1212-1213`：可达状态 BFS 的 attrs 未包含 `_before_menu`/`_menu`（layer/index/notice），其 caption 网无法独立验证『退出回原页』的全部路径；本轮新增的专门测试 + 我的独立 BFS（含这些字段，0 违反）已补足此盲区，建议把这几个字段并入该 attrs 以长期防回归。
- 观感说明（非缺陷）：菜单根页 HDR Capture 默认显示 `HDR AUTO`，不是手册示例 `OFF`；因 `root_values(hp)['hdr']=hp.value('filter')` 已在 m102 注明并被测试断言，属有意。

## 5. 残留风险 / 未独立复核

- 未操作桌面、未发系统输入：未独立复核对真实 visible 窗口的点击/截图；CUA 系统点击曾 timeout 已如实披露；本报告的『可达』= 代码路径+隐藏 Tk smoke（lead 的 `event_generate` 结果我未亲跑）+ 纯逻辑 BFS。
- 4WU/4WD 真实点击依赖 `bridge.tap_matrix` 固件采样返回 press+release（与 4WL/4WR 同机制）；我用 fake bridge 读路径与代码确认，未在本机对真固件采样做实测。
- 小屏/DPI/多屏未穷举（主窗 1308 高）；uI 截图 bounds（main 1036×1308 等）仅文档叙述，我核了 3 张图片尺寸/sha。
- 未跑全量 gate；`m103_gate_full_631.txt` 已由他人跑得 631 passed。

（addendum 完）

## 6. v34 收尾修订（`043bf18`）addendum — 复核通过
- 三处均修到位：`run_ui.py` docstring / `--realscreen` argparse help 已改『13 键 7+6 + MENU 宿主演示菜单』（`grep '11 键'` 为 0；我实际跑 `run_ui.py --help` 输出含『v34 键条 13 键 2 行（7+6）… MENU(KEY90) 在 status/panel/select/liveview 进/出宿主演示菜单』）；`app.py:1557-1570` handler 异常改显『按键 %s：宿主界面动作异常（%s）』（sticky 2.5）；`tests/test_ui_realscreen.py:1212-1250` BFS attrs 增 `_before_menu` + menu layer/index（非 menu 页折叠 None），下标同步修正（st[8] movie / st[9] panel_variant）。
- 我复跑该 BFS 用例：1 passed；无新增问题。**v34 收尾复核通过**（无 Blocker/Major/Minor；原 1 Minor + 2 Nit 已闭环）。
