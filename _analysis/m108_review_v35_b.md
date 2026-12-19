# m108 独立复核 · v35.0 Phase B（Menu P2）· reviewer-v35-b

- 复核对象：`HEAD a6b2e9e`（v35.0 Phase B：宿主演示菜单 P2）相对父提交 `dbddfe8`（共 14 文件，+2372/−373）。
- 范围：`k3ii/ui/hostmenu.py`、`k3ii/ui/realscreen.py`（render_menu + RealStatusSource）、`run_ui.py`、README、`_analysis/m106_manual_menu_p2_extract.md`、`_analysis/m108_v35_menu_p2.md`、全部改动测试、v35 四份 docs。
- 方式：静态读码 + 只读小探针（临时脚本在仓库外 `F:\gfx100s-emulator\_review_tmp_v35b`，事后清理）；**未改代码/测试/文档，未提交，未跑 pytest/Tk/全量 gate**。主代理的 gate 日志（`_analysis/m108_gate_v35_b.txt`）只作只读参考：`646 passed, 1 warning in 416.35s`、wrapper exit 0。
- 审查基准：`/` 为 `pentax/` 仓库根；行号对 `a6b2e9e`。

## 0. 结论（先看这里）

| 级别 | 数量 | 摘要 |
|---|---:|---|
| **Blocker** | **0** | 未发现阻断问题。 |
| **Major** | **2** | **M1 窗口常驻图例仍是 P1 口径（必修，文案+测试）**；**M2 m108 把隐藏 smoke 写成 `event_generate` 路径（必修，报告/证据口径）**。两者都**不是**状态机/数据功能缺陷。 |
| Minor | 5 | M1–M5（见 §3，均为可选改进/覆盖缺口） |
| Nit | 3 | N1–N3 |

**必须修项：M1、M2**（都是文本/证据问题，改动小、不动核心逻辑）。
**核心结论：14 页签顺序、4WL/4WR root/detail/submenu 语义、4WOK、MENU back、Playback→B1 恢复、只读 detail 不改 HostParams——未发现错误；91 顶层/60 组内与 m106 逐项核对无抄错。**

## 1. Major（必修）

### M1 [Major·必修] `REALSCREEN_KEY_LEGEND` 未随 P2 更新 → 窗口常驻「按键说明」图例仍描述 P1 行为，和同段 P2 上下文自相矛盾

- 位置：`k3ii/ui/realscreen.py:125-133`（图例；`key_help_text` 在 :2092 末尾一律拼接它）。
- :127 仍写「MENU（KEY90）：在 Status / Control Panel / selection / Live View 页进入宿主演示菜单 …；根页再按退出回原页。」——**没提 Playback 内 MENU→B1**（但 :2079-2088 的 pb_* 上下文已写「MENU → 宿主演示菜单（B1…）」）。
- :129 仍写「4WL 左 / 4WR 右：Control Panel 页切 A / Live View / C 布局；Menu 子菜单改值 …」与「4WOK：Menu 根页进 Image Capture Settings 子菜单/子菜单确认」——**没提根页 4WL/4WR 切 14 页签、4WOK 打开只读 detail/无子项提示、4WU/4WD 在 detail 选子项**。照这条图例读，会以为菜单根页 4WL/4WR 仍无动作（P1 行为）。
- 为什么测试没抓到：`tests/test_ui_realscreen_menu.py:365-407` 的 `test_menu_help_context_and_legend_for_p2` 名字带 legend，实际只断言旧串 `'4WU 上' in body`、`'4WD 下' in body`（:369）和「4WOK：Menu 根页进 Image Capture Settings 子菜单/子菜单确认」（:373）等，**不检查图例是否包含 P2 语义**；它断言的是 :2070-2072 的上下文（含切页签），图例只是顺带出现。
- 影响：用户长期可见的主图例漏掉本轮核心交互（切页签/只读 detail/Playback MENU），且与同屏 context 冲突；属于帮助文案正确性。
- 建议修法：更新 :127（加「Playback 内也进，B1 起，退出回原回放页」）与 :129（加「根页 4WL/4WR 切 14 页签」「4WOK 根页→子菜单/只读 detail/提示」「detail 4WL/4WR/4WOK 只读提示」）；在 :365 测试中加对 P2 图例串的断言（如 `'14 页签'`、`'Playback'`、`'只读'` 必须出现在 legend 段）。

### M2 [Major·必修] m108 把隐藏 Tk smoke 写成「`key_canvas.event_generate('<Button-1>')` 点击路径通过」——实际脚本是 `_on_key_click` 直调；且脚本/日志被 gitignore，不在提交内

- 位置：`_analysis/m108_v35_menu_p2.md:69` 写「隐藏 Tk click smoke：`_analysis/refs/v35_menu_click_smoke.py` 真实 `TkApp` + `key_canvas.event_generate('<Button-1>')` 点击路径通过；日志 `_analysis/m108_v35_click_smoke.txt`」。
- 实际：`_analysis/refs/v35_menu_click_smoke.py:34` 是 `app._on_key_click(SimpleNamespace(x=x+w/2, y=y+h/2))` —— 直接调按钮回调（仍走 `hit_test(_key_rects)` → `_press_key` → handle_key → capture，所以 smoke 本身有效、PASS），**没有经过 Tk 的 `<Button-1>` 绑定/事件分发**。`_analysis/refs` 里没有 v35 的 event_generate 脚本（只有 v34 的 `v34_menu_event_smoke.py`）。所以这句「event_generate 路径通过」不成立。
- 证据链：`.gitignore:44` 忽略 `_analysis/refs/`、`.gitignore:13` 忽略 `_analysis/*.txt` → smoke 脚本与日志都没进 a6b2e9e；clean clone 无法复现/审计这条「隐藏 smoke 过」。m108 :84 已承认「未做真实系统鼠标/物理键盘输入」，因此不要把它写成真实事件路径已验。
- 建议修法：把 :69 改为「真实 TkApp + `_on_key_click` 直调（hit_test→_press_key→handle_key→capture）；**未**走 Tk event 绑定（P1 的 v34_menu_event_smoke 本轮未重跑）」；或补跑本轮 `event_generate('<Button-1>')` hidden smoke 并记录。同时注明 `_analysis/refs/*` 是本地未入库证据（或把可复现脚本内容/关键断言写进 m108）。

## 2. 已验证通过（按审查提纲）

### 2.1 正确性 / 状态机（未发现功能错误）

- **14 页签顺序**：`MENU_TAB_ORDER = A1,A2,A3,A4,B1,C1,D1,D2,D3,D4,E1,E2,E3,E4`（`hostmenu.py:293`；`CATEGORIES` :267-273 与其一致，B2/C2 不存在）；4WL/4WR 在 root 用扁平序 modulo，从 B1 右→C1、左→A4 正确（`switch_tab` :422-430）。
- **root 4WL/4WR** 只 `switch_tab`（重置 root_index=0、清 notice），**submenu 4WL/4WR** 只 `adjust`（前三项 host_params.step、RAW 仅提示），**detail 4WL/4WR/4WOK** 只置只读 notice 返回 False 不改 HostParams；`switch_tab` 在非 root 返回 None、不动 tab（:424-425）。`_handle_menu_key` :2196-2202 映射正确。
- **4WOK**：root 分类为 1 submenu / 13 detail / 77 notice（`enter` :449-475；测试 :265-288 遍历 91 行）；submenu→confirm 回 root 带 notice；detail→readonly 原地；无子项→NOTICE_ENTER_OTHER。
- **MENU back**：submenu/detail→root（detail_item_id/detail_index/notice 清空，保 root_index/tab）；root→exit 回 `_before_menu`，`_restore_origin_caption` :2104-2111 对 panel 变体/CAPTION、pb_detail movie、其余 CAPTIONS 均正确。
- **Playback 内 MENU**：`handle_key` :2219-2224 统一入口，`_before_menu=page`、Playback 起 B1、其余 A1；退出恢复 `_pb_mode/_pb_sel/_pb_detail_part/_pb_detail_kind/_before_playback`（未在菜单路径改这些字段；BFS 13 类逐一断言，`tests/test_ui_realscreen.py:1276-1297`）；movie caption 在返回后仍 `CAPTION_PB_DETAIL_MOVIE` 且 `capture()` 仍 28 项 movie 画面；pb_select 的 `_pb_sel`、pb_hist_rgb 的 RGB 状态都保留。
- **边界/异常输入**：`HostMenuModel` 对非法 layer/tab、DETAIL 初建、非 A1 的 SUBMENU 抛 ValueError（:373-381）；`render_menu` 对非法 layer/tab、SUBMENU 非 A1、缺 detail_item_id、无名/无子项父项、sub_values 长度≠4 抛 ValueError（:1648-1676）；越界 root_selected/sub_selected/detail_index 取模；`detail_index` 用 `% n`（:1729）。**未发现越界/除零可走到的路径**（detail 层只能由有 children 的 enter 进入；detail `move` 的 `% n` 不会遇 n=0）。
- **只读不改 HostParams**：detail 的 `adjust` 在 `host_params.step` 之前早返回（:489-491）；`tab_values` 只读 `value()`；`_menu_values` 只读。测试 :324-362 + :360-376 已断言 `status_values()` 与 `changed_keys()` 不变；我另做 8×120 步全键随机游走（506 个 menu 步）无异常、全部 13 个 detail 的每个 index 渲染无异常。
- 实际小探针（只读、未落盘 repo）：`render_menu` 13 个 detail × 全部 index 渲染 0 错；detail 循环 move 全部回 0；所有 14 tab 的 root 与 13 个 detail 全行 `_menu_fit_text` 无截断（hint 最大 272px/480，footer 305/480，7 行/6 行/5 行行距与 246 分隔线不相撞）。

### 2.2 手册数据一致性（对照 m106 逐项核对：无抄错）

- 14 页签的 91 个顶层标签/顺序与 m106 逐项一致（A1 7、A2 7、A3 6、A4 6、B1 6、C1 7、D1 7、D2 7、D3 5、D4 6、E1 7、E2 7、E3 7、E4 6）；类别合计 Rec 26/51、Playback 6/4、Movie 7/0、Set-up 25/5、Custom 27/0 = 91/60，与 m106 §8 一致。
- 60 个组内行标签/默认值逐项对 m106 无发现抄错：A1 HDR 3（Off / +/-2EV / On）+ capture 4（HostParams 前 3 项 + PEF）；A2 Lens 4、D-Range 2、GPS 4；A3 Live View 6（含末尾 Composition Adjust. Off）、Electronic Level 2；A4 Instant Review 6、Digital Preview 4、E-Dial 12 模式行 + Rotation Direction（=13；顺序为 12 行后 Rotation Direction，与 m106「The next L2 row after the 12 mode rows is Rotation Direction」一致）、Button Customization 3；B1 Slideshow 4；D1 LCD Display 3；D2 File No. 2。E-Dial 12 行三元组与 m106 表逐格一致（含 `Tv, Av, ->P`、`-, ISO, -`、`P LINE`、4 个 `[movie-camera icon]` 行）。
- 页号元数据（`MENU_TABS[*]['pages']`）逐项对 m106 tab inventory 一致（A1 p.20/PDF22 … E4 p.26/PDF28；B1 23-24/25-26 等）。
- 已披露的「非手册原样」偏差都在 m108 §2.2/§6、入口 §3：A1 值沿用 P1（card `1` vs Sequential Use、AF Assist `ON` vs On、Digital Filter `OFF` vs No Filter、HDR 根值随 HostParams `HDR AUTO` vs 手册 Off、Pixel Shift `OFF`、capture `RAW 24M`）；Memory 长句默认 → `-`；Language/W 为 Language/言語 的 ASCII 占位；Movie Capture Settings `[FullHD]/30p`；4 个电影图标行不展开；E1–E4 与渲染 C1–C4 字形异常已记录。**不构成错误**，但见 Minor M4（HDR 组内子项与根值口径不一致）与 Minor M2（未全量锁 golden）。
- 未发现过度宣称：检索「完整菜单/完整复刻/真实输入/真机菜单树/逐字/100%」，改动文档均明确「非真机菜单树 / 非实时相机设置 / 非固件像素 / 不是完整复刻 / 图标与长句已摘要」；`menu_scope` / CAPTION_MENU / 屏幕 footer 也都写边界。

### 2.3 测试质量 / 覆盖

- 计数：AST 静态数 `def test_` 全仓 **632**（与 commit 说明一致）；`tests/test_ui_hostmenu.py` 12 个、`tests/test_ui_realscreen_menu.py` 11 个（P1 为 5/6，+7/+5=+12）；主代理 gate 日志 646 passed（我未跑）。
- 新测试确有断言、基本不是自证：`EXPECTED_TABS` 独立 golden、91/60 与类别合计硬编码、E-Dial 13 行逐项标签+默认值、只读 detail 前后 `host_params.status_values()` 相等、in/out 后 status/ pb_std / pb_detail movie PNG 字节相等、14 tab 像素互不相同且取模（`render_menu(root_selected=8)==(1)`、`-1==6`）、Playback movie caption 恢复。
- **BFS 改造**：`tests/test_ui_realscreen.py:1248-1253` 在 BFS 里跳过 KEY90，随后 :1276-1297 按 (page, panel_variant, pb_detail_kind) 得 13 类，逐类真 `handle_key('KEY90')` 进入（A1/B1）→ 退出，并比对 page/caption 及 5 个 playback 内部字段；并在 :1263 声明 BFS 不应出现 menu 态。**非菜单态 caption 覆盖没有降低**（旧 BFS 的 menu 态 caption 检查由入口断言 + 定向测试接管）；13 类代表态覆盖全部页面类型（含 panel A/LV/C、pb_detail Still/Movies、pb_hist_rgb、pb_none）。残留：只取每类第一个代表态，未把 `_pb_detail_part=2` 的 still 单独作为一类（state 仍比对 part 字段，风险低）；BFS 现不枚举「菜单内部各 tab/ detail 态的 caption 恒为 CAPTION_MENU」，但 `handle_key` menu 分支不改 caption，可接受。
- **隐藏 smoke**：`_analysis/refs/v35_menu_click_smoke.py` 隐藏 Tk + 真 `TkApp`，用 `_on_key_click` 直调（非 event binding，见 M2），断言覆盖 13 键布局、A1 子菜单改像素 24M→14M→24M、4WOK confirm、4WL 回 E4、A2 Lens 只读、A4 E-Dial 13 行回绕、Playback B1→pb_std caption、help。证据文件被 gitignore（M2）。
- **未覆盖/覆盖薄弱**（可选）：① 全量 60 子项 golden（见 M2）；② detail 的 7 行窗口/hint/滚动偏移无断言（见 M3）；③ 退出后的 PNG 等价比对只有 status / pb_std / pb_detail movie（`tests/test_ui_realscreen_menu.py:111-183`），pb_select/pb_hist/pb_hist_rgb/pb_none/pb_detail still p2/panel LV 只有 caption+字段（BFS）；④ 未测「切过 tab 后退出再进菜单是否回 A1」及连续多次进出；⑤ detail 的 read-only 标题/hint/read-only 标签文本没有自动断言（靠像素差+视觉表）。

### 2.4 文档诚实边界

- 入口/收口/README/m108 的口径总体诚实且一致：宿主演示、非真机菜单树、非实时设置、非固件像素、不写固件、只读 detail、仅 Image Capture 3 个 HostParams、91+60 统计、m106 纠错记录、E1–E4 字形异常、A1 值沿用 P1 口径均写明；未发现「完整菜单表/真机菜单树/已实现真实输入」类过度宣称。`run_ui.py` docstring/`--help`/模式串同步。
- 提交时点的 TBD（gate/clean-clone/复核待填）属如实标注「待跑」；主代理 gate 已另行通过（646 passed）。
- 例外：见 M1（UI 内图例过期）与 M2（m108 的 event_generate 叙述）；另 m108 :66 「含 E-Dial 13 行窗口」在单测里只有 0 vs 12 像素差（覆盖说法偏强，见 M3）；m108/入口「19 UI focused 154 passed」在提交内没有选择清单/命令可复现（Nit N2）。

## 3. Minor（可选，建议但不阻塞）

### M1 [Minor] `_restore_origin_caption` 丢失 panel 的 HostParams 改值后缀；直到下一次 `capture()` 才恢复
- 位置：`k3ii/ui/realscreen.py:2104-2111` 用 `PANEL_CAPTIONS[self.panel_variant]`，而 panel 页正常 caption 是 `panel_host_caption(..., host_params.panel_overrides())`（:1841-1842，定义 :116-122，有改值时追加「· 宿主改值格：…」）。
- 复现（探针）：`set_host_param('jpeg_quality','BETTER')` → panel A `capture()`（caption 带后缀）→ `KEY90` → `KEY90` 退出：`caption` 无后缀、≠退出前；再 `capture()` 后又带后缀并 equal。Tk 流程在 `_on_direct_without_fold`/`_on_matrix_tap` 后立刻 `capture()`，所以多半只是 API 级瞬时不一致（且 P1 已如此）；但 P2 菜单能改 HostParams 后更易触发。
- 建议：panel 分支改调 `panel_host_caption(self.panel_variant, PANEL_CAPTIONS[self.panel_variant], self.host_params.panel_overrides())`，并加一条「panel+改值→菜单→退出，caption 立即带后缀」回归。

### M2 [Minor] 60 个组内子项只有部分标签/默认值被 golden 锁住（GPS / Electronic Level / Digital Preview / Button Customization 等只验了数量）
- 位置：`tests/test_ui_hostmenu.py:164-196` 只逐项断言 lens_correction、slideshow、instant_review（标签）、edial_programming、lcd_display、hdr、file_no、live_view；`tests/test_ui_realscreen_menu.py:356-357` 补了 drange。**GPS 4、Electronic Level 2、Digital Preview 4、Button Customization 3 的标签/默认值没有任何断言**（只由 :50-56 GROUPS 的 count 覆盖）。我另行对照 m106 确认这 13 行数据本身正确，但今后若抄错其中任何一项测试不会红。
- 建议：加一份 14 组全 60 行的 `(label, default)` golden（或从 m106 生成的表）逐项断言；退一步至少补上述 4 组的标签+默认值。

### M3 [Minor] detail 7 行窗口/`rows a-b/n` 提示/选中强制可见 没有自动断言；m108 对「13 行窗口」的测试覆盖说法偏强
- 位置：`render_menu` :1728-1747 的窗口逻辑；测试 `tests/test_ui_realscreen_menu.py:68-92` 只做 detail_index 0 vs n−1 的像素不等 + 取模等价（D2 file_no）。没有断言 13 行时 `start` 的取值（index 12 → 7–13/13）、hint 文本、选中行必在窗口内。m108 :66 写「含 E-Dial 13 行窗口」。
- 建议：加一个把 `_text`/`_menu_row` 调用抓下来的单测（或暴露小纯函数 `detail_window(n, sel)` 并测 0/3/4/6/12 → start 0/0/1/3/6），断言 `rows 7-13/13`、窗口 7 行、选中必在显示区。

### M4 [Minor] `render_menu` 的 detail 参数校验漏掉「有 submenu 的父项」：`detail_item_id='capture'` 会被当只读 detail 渲染
- 位置：`realscreen.py:1654-1660` 只用 `hostmenu_detail_children` 非空判父项；`detail_children('A1','capture')` 返回 `SUBMENU_ITEMS` 4 项（`hostmenu.py:351-359` 不看 `submenu`），于是 `render_menu(tab_code='A1', layer=DETAIL_LAYER, detail_item_id='capture')` **成功渲染** `read-only` 标题 + 4 行默认值全 `-`（探针实测）。
- 可达性：`HostMenuModel.enter()` 先判 `submenu` 所以 UI 走不到；仅 API 直接调用时出现不一致/误导。
- 建议：detail 校验同时拒绝 `it.get('submenu')`（或 `hostmenu_detail_children` 对 submenu 父项返回 ()），并加一条 `pytest.raises(ValueError)`。

### M5 [Minor] 只读 detail 值口径与 A1 根值在 HDR 上会不一致（已披露但值得写清/统一）
- 位置：`hostmenu.py:53-57` HDR 子项 `HDR Capture Off`（固定手册默认） vs `root_values` :315-324 用 `host_params.value('filter')`；默认 HostParams 下根页 HDR 显示 `HDR AUTO`（截图），进 HDR detail 却显示 `HDR Capture Off`。A1 子菜单里 `format/pixels/quality` 也会同样出现根页跟 HostParams、detail（无）默认。m108 已声明「detail 值=手册默认/示例、A1 根值沿 P1 宿主口径」，但未点这个「同一行根/子值可不一致」。
- 建议：在入口/帮助边界加一句；或 detail 的 HDR Capture 子项也读 host filter（实现取舍；不是必须）。

## 4. Nit

- **N1** 未用 import：`realscreen.py:59-64` 的 `MENU_CATEGORIES`、`ROOT_ITEMS`、`hostmenu_root_values`、`hostmenu_item_default_display` 只出现在 import 行（在文件中零引用）；可删。
- **N2** m108/入口写「19 UI focused 154 passed」，提交内没有给出 19 个文件清单或可重放命令（主代理 gate 646 通过为证）；建议补一行列出选择集或贴命令。
- **N3** `switch_tab` 不重置 `sub_index`/`detail_index`（`hostmenu.py:427-429`）；虽然 `back()` 清 detail、`enter()` 清 sub_index，实际无感；可在 switch_tab 里一并归零更稳。另 `info['detail_values']` 在 `_render` :1897 重算一份 `detail_values`，与 `render_menu` 内的 `dvals` 重复计算（微小）。

## 5. 局限

- 未运行 pytest / Tk / 全量 gate（按 lead 要求；主代理 gate 已 646 passed）；未跑 `test_playback_caption_matches_state_for_all_reachable_states` 实测耗时；`19 UI focused 154` 未独立复算。
- 数据一致性为人工对照 m106 全文 + 本文件 §2.2 摘要，未写自动解析器（m106 是 markdown 表）。
- 未做真实系统鼠标/键盘输入；未看 CUA 截图（本轮无 v35 截图入库）；视觉仅看 `_analysis/refs/v35_menu_p2_sheet.png`（A1/A3/A4/D1、E-Dial 7–13、Image Capture 子菜单）确认高亮/页签/窗口正常。
- 除本文件 `_analysis/m108_review_v35_b.md` 外未写仓库内任何文件；探针临时目录 `F:\gfx100s-emulator\_review_tmp_v35b` 在仓库外，已清理。

## 6. 复核后补充（工作树，未提交）：长 caption/help reqW/reqH 超预算 → 主代理已修，复核确认

- 复核时点 `a6b2e9e` 的 `CAPTION_MENU`（:270-273，约 109 字）与 menu root 帮助上下文（:2069-2073）较长；我完成读码后，主代理在工作树（未提交）里把 `CAPTION_MENU` 缩短为「背屏：宿主演示菜单 Menu P2 · 手册 印刷 p.19/PDF p.21 版式 + 印刷 p.20–26/PDF p.22–28 5 类 14 页签目录（宿主绘制 · 仅 Image Capture Settings 可调 · 非固件像素/非真机菜单树/非实时相机设置）」，并缩短 root help 上下文（`realscreen.py:2069-2072`），同步 `tests/test_ui_realscreen_menu.py:378-381` 的 token。
- 主代理实测（其消息/自检）：MAX_REQ=1293、MAX_REQ_W=1017、captionW=997，均在预算内 → 记为**已修**。该修只动文案与断言 token，不动状态机/渲染；尚未包含在 a6b2e9e，行号其余仍按 a6b2e9e。
- 复查该工作树 diff 后确认：`REALSCREEN_KEY_LEGEND`（:125-133）与 `test_menu_help_context_and_legend_for_p2` 的图例断言（:368-373）**未改** → **M1 仍成立**；M2 不受影响，仍待改报告或补 smoke。

---

# 7. Addendum（第二轮只读复核）：`c639601` 复核修复闭环确认

- 复核时点：`HEAD c639601`（父 `e16b0b9`；`a6b2e9e` → `e16b0b9` gate 收据/视觉 → `c639601` 复核修复）。方式：只读 `git diff e16b0b9 c639601`（hostmenu/realscreen、两个测试文件、README/四文档/m108/m109、本报告入库）+ 只读小探针；**未跑 pytest/Tk 重任务、未改代码**；复核开始时 working tree 干净。
- **结论：M1、M2 均已闭环；5 个 Minor 中 M1–M4 已修、M5 已写入文档；3 个 Nit 已处理。未发现修复引入的新功能问题。仍 0 Blocker、0 新增 Major。**
- 新增仅 1 条**时点 Nit**（N4）：`README` 已写「**648 项全绿**」但 c639601 时最终全量 gate 仍为 `待填`（m108 §8、收口 §5「FINAL_GATE 待填」；我查 `_analysis/m108_gate_final*` 尚不存在）。此前只有初轮 646 gate 与 focused 156；请最终 gate 实跑后再保持「全绿」表述并在收口/入口回填。

## 7.1 逐项闭环

| 上轮 finding | c639601 修复（文件:行号） | 复核 |
|---|---|---|
| **Major M1** legend P1 残留 | `realscreen.py:124-133`：:126 加「Playback 内也进入（B1 起，退出回原回放页/movie caption）」；:128 加「菜单根页切 14 页签」「detail 仅提示只读」「根页进 … 打开只读 detail/无子项提示」「4WU/4WD … detail 选子项」；`tests/test_ui_realscreen_menu.py:419-442` 对 legend 做 P2 专项断言（并断言旧 P1 串不再出现） | **闭环**。探针确认 legend 含「菜单根页切 14 页签」「Playback 内也进入」；新断言真实锁 legend（不再只锁 context） |
| **Major M2** 报告误称 event_generate | `m108_v35_menu_p2.md` §4（约 :69-73）改为：① click smoke = **直接 `app._on_key_click(SimpleNamespace(x,y))`**（hit_test→_press_key→handle_key→capture，**不是 Tk 事件绑定**）② 另跑 `_analysis/refs/v35_menu_event_smoke.py`（可见 Tk；:29 `app.key_canvas.event_generate('<Button-1>', x=..., y=...)` 绑定路径）③ 明示两者为本地 ignored、clean clone 不能重放，关键断言记入 m108；入口/收口同步「不是 OS 真实鼠标/键盘」 | **闭环**。文件存在（`v35_menu_event_smoke.py` 5470B，00:50:54；log 482B，00:51:05，末尾 `visible Tk event_generate smoke PASS`）；不再宣称 OS 输入 |
| **Minor M1** panel 改值后缀 | `realscreen.py:2113-2118`：`_restore_origin_caption` panel 分支改 `panel_host_caption(self.panel_variant, PANEL_CAPTIONS[self.panel_variant], self.host_params.panel_overrides())`；新增 `tests/test_ui_realscreen_menu.py:151` `test_menu_restore_panel_caption_keeps_changed_suffix` | **闭环**。探针：panel A + `jpeg_pixels=14M` → 进出 MENU 后 `caption == before` 且含「宿主改值格」「JPEG Pixels」为 True |
| **Minor M2** 60 子项 golden | `tests/test_ui_hostmenu.py:60-77` `EXPECTED_DETAILS`（13 个只读组 × 60 行标签+默认值）；:182-192 逐项断言 + `inspected == GROUPS − capture` + `detail_children('A1','capture') == ()` | **闭环**（13 组 60 行全量 golden；我已对照 m106 核过值无抄错） |
| **Minor M3** 窗口/hint 断言 | `realscreen.py:1611-1622` 新增 `_menu_window(n, sel, max_rows=7)` 纯函数；:1709/:1741 root/detail 共用；新增 `tests/test_ui_realscreen_menu.py:113-149`：6/7/8/13 行、全 sel 可见性、越界取模、ValueError、monkeypatch `_text` 捕获 `rows 7-13/13`/`rows 1-7/13`/read-only/hint 文本 | **闭环**。探针：`_menu_window(13,12)==(6,7)`、`(13,0)==(0,7)`、`(6,5)==(0,6)`；旧公式等价 |
| **Minor M4** capture 当 detail | `hostmenu.py:351-361` `detail_children` 对 submenu 父项返回 `()`；`render_menu(... detail_item_id='capture')` 抛 ValueError；测试 `tests/test_ui_realscreen_menu.py:91` 加该 kwargs、`test_ui_hostmenu.py:191` 断言 | **闭环**。探针：`detail_children('A1','capture')==()`、`detail_values==[]`；原有 `enter()` submenu 分支不受影响 |
| **Minor M5** 根/子 HDR 值不一致 | 文档补明：m108 §6、入口 §3、收口 §2「根页 HDR 跟 HostParams 默认 HDR AUTO，只读 HDR detail 显示手册默认 Off；detail 是手册值示例」 | **已记录**（按上轮建议；不改实现，合理） |
| **Nit N1** unused import | `realscreen.py:59-63` 删 `MENU_CATEGORIES`/`ROOT_ITEMS`/`hostmenu_root_values`/`hostmenu_item_default_display`，仅保留有引用的 import | **闭环** |
| **Nit N2** focused 选择集 | 收口 v35.0 §3 给出 19 文件清单 + `-o addopts= -p no:cacheprovider -q`；m108 记 156 passed/8.69s；我按该 19 文件静态 AST 数 `def test_`=**156**（无缺文件），与 19 UI focused 156 一致 | **闭环** |
| **Nit N3** switch_tab 归零 | `hostmenu.py:424-436` `switch_tab` 增加 `sub_index=0; detail_item_id=None; detail_index=0`；`tests/test_ui_hostmenu.py` :293-296 加断言 | **闭环**。探针：A2 detail→back→switch_tab(2) → A4/root_index 0/sub 0/detail 0/None |

## 7.2 对修复的额外回归检查（只读，未发现新问题）

- 分寸：`detail_children` 对 capture 返回 `()` 后，`HostMenuModel.enter()` 仍先判 `submenu` → 仍进 `image_capture`（未受影响）；`tab_values`/`item_default_display` 仍看 `children`（未受影响）。
- `_menu_window` 为旧窗口公式的等价提纯（n≤7 → (0,n)；13 行 sel=12 → (6,7)）；`render_menu` 调用点替换后像素行为应不变（测试仍断言 detail 0 vs n−1 不同、取模、14 tab 互异）。
- `switch_tab` 归零不改变 root 切换结果（root_index 仍归零/tab 循环）；`back()` 后暂存 detail 本来就被清理，额外归零无副作用。
- `panel_host_caption` 调用与 `_render('panel')` 的 :1851 同式（同 variant/overrides），不会产生双重后缀（caption 是重新构造，非追加到旧 caption）。
- 静态计数：`def test_` 全仓 **634**（+2：hostmenu 仍 12，realscreen_menu 11→13）；与 c639601 commit/README/m108 的 648 collect（634+14）、focused 156 一致。
- 文档：README/入口/收口/验收/推进/m108 已同步 648/634/156、reviewer 闭环说明、HDR 根/子差异、预算实测（`_analysis/m108_layout_budget.txt` 存在，末行 `MAX_REQ 1293 MAX_CAPTION_W 997 MAX_REQ_W 1017`，各 tab reqW/reqH/helpH=329 一致）、visible event smoke 与「非 OS 输入」边界；本报告已被 c639601 纳入（115 行，含 §6）。
- 未发现新的过度宣称：仍明确非真机菜单树/非实时/非固件像素；visible Tk event_generate 只称 Tk 绑定路径、不称真实 OS 鼠标。

## 7.3 残留（均非阻塞）

- **N4（新，时点 Nit）**：`README`「648 项全绿」在 c639601 时先于最终全量 gate（m108 §8 与收口 §5 仍「待填/FINAL_GATE」）。请最终 gate（预期 648 passed）实跑后回填；若最终 gate 有任何 failure，需同步改「全绿」措辞。
- 上轮 §5「局限」仍适用：我本轮未独立跑 pytest/Tk/全量 gate、未复算 156 passed 的实跑耗时（仅按清单静态数=156）；未验 clean-clone。


