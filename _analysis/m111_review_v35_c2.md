# reviewer-v35-c2 独立复核：Phase C2（95cbde6 vs 6bacc3e）

> 只读复核；未改代码/测试/文档/截图；未跑 pytest / 全量 gate / 长 Tk。方法：`git diff 6bacc3e 95cbde6` 全量阅读；核心源码/tests/docs/三张截图逐项核对；纯几何探针（720 组 work×anchor×items）；两个短命隐藏 Tk 探针（withdraw 与 alpha=0 已映射，最大 ~1s，均 os._exit）；不采信 lead 已实跑 gate（670 passed/435.67s、nofont 190+5、clean-clone）作为我独立重跑结论，仅引用。

## 0. 总评

- **0 Blocker**：未发现阻断 C2 gate 收据/进入 C3 的硬故障；本机 2560×1392 三面板 tile_right、CUA bounds、现有测试与截图相符。
- **4 Major、6 Minor、4 Nit**（见下）。其中 M1/M4 是产品几何/交互缺口（建议 C3 前修）；M2/M3 是测试证据与口径问题（不影响当前运行路径，但影响“已验证”的成色）。
- 关键实测：C2 CUA 报的 main(15,8,1036×1325)/float(1060,39,515×440)/controls(1578,39,587×658)/body(1060,700,790×312) **可由 anchor=(16,39,1034,1293)、gap=3 复算得到**：tile 输出 float(1053,39)/controls(1571,39)/body(1053,700)，加本机 ~7px 可见左框偏移即 CUA 值；截图尺寸 1036×1325、587×658、1036×704 与报告一致。

## 1. Major findings

### M1（Major）`plan_panel_positions` 在 anchor 不在工作区内时（多显示器/窗口拖出屏幕）输出可越出工作区，违背“全部限制在工作区内”
- **位置**：`k3ii/ui/panel_layout.py:141-159`（tile_right `rx0=ax+aw+gap` 从 anchor 直接算；tile_left `l_avail=(ax-gap)-(l+margin)`、`x0=ax-gap-uw`，两端都未与 `[l, l+ww-margin]` 求交/验证 `_inside`）。
- **证据（纯探针，不含 Tk）**：720 组 `work×anchor×items` 中 283 组有越界，全部集中在 anchor 横向越出 work 的组；anchor 在 work 内时 0 违例。例：`plan_panel_positions((1600,100,1034,1293), ITEMS, (0,0,1366,728), gap=3, margin=2)` → `tile_left`，float `(1082,100,515,440)`、controls/body 亦越出 1366 宽；`work=(0,0,2560,1392), anchor=(4000,100,1034,1293)` → float `(3482,100)` 整窗在 work 外；反向 anchor=(-4000,…) → tile_right 返回负 x。多显示器（SPI_GETWORKAREA 只取主屏，anchor 在第二屏）即可触发。
- **为什么**：`tile_right/tile_left` 只用 anchor 算“可用宽度”，默认 anchor 在 work 内；`arrange_panels` 也没先把 anchor 夹回 work 或把结果再 `clamp_point`。
- **建议**：tile_right/left 候选区域先与 work 相交，且返回前逐面板 `_inside` 校验；不满足就退 tile_work/cascade（cascade 逐点 clamp）；`arrange_panels` 在 anchor 部分/完全出 work 时把 anchor 夹回 work 再算，并对最终 pos 做在界断言。补测试：anchor x 为负、大于 work 右缘、第二屏坐标。

### M2（Major，测试质量）隐藏 Tk “滚动可达”断言在 **withdrawn（未映射）** 根窗上做：Canvas 实际 1×1，`yview_moveto(1.0)` 必然到底，未验证真实 1034×672 视口滚动
- **位置**：`tests/test_ui_c2_responsive.py:15-63`（`_HiddenTk.__init__` 调 `withdraw()`；probe 只 `update()`，从 `deiconify`）；断言 `:131-140, 158-172`（`yview_moveto(1.0)`→`yview[1]>=0.999`、`region[3]>=content_req[1]-2`、`params_bottom`）。
- **实测（我的 withdraw 探针，同样的 fake 宿主/`main_size=(1034,1293)`/sim 1366×728）**：`root.geometry()`=1034x672+158+8、`root.winfo_width()`=1034，但 `_scroll_canvas.winfo_width()==1`、`winfo_ismapped()==0`、`_content.winfo_ismapped()==1`、`xview ≈ [0,0.00082]`、`yview ≈ [0,0.0009]`。`_on_scroll_canvas_configure` 从未带真实宽度运行（内容窗宽 itemconfigure 分支未走过）。该状态下 `yview_moveto(1.0)` 得到 `yview[1]=1.0` 是平凡结果，不能证明 1034×672 视口能滚到底；`content_req/region` 只是 req 几何（未映射也计算）。
- **补证（alpha=0 已映射 1 秒探针，改 fake 宿主）**：canvas 1017×655、content 1218×1117、region `0 0 1218 1117`、xview `[0,0.835]`、yview `[0,0.586]`，`yview_moveto(1)`→`[0.4136,1]`、`xview_moveto(1)`→`[0.165,1]`。说明**实现本身在映射后是工作的**，但现有测试没测到这一层（尤其是 `_on_scroll_canvas_configure` 的设置内容宽度与水平滚动，150% 下 1218>1017 完全没断言）。
- **建议**：probe 改为 `withdraw` 后 `deiconify()`（或 `attributes('-alpha',0)`）并 `update()`；增加断言 `canvas.winfo_width()==fit_w-滚动条宽`（至少 >1000）、`content.winfo_width()>=canvas`、`xview()[1]<0.999` 且 `xview_moveto(1)` 后 `[1]>=0.999`、`yview` 相对跨度 <1 且到底；再覆盖 125/150% 与菜单页。现有断言最好保留但标注只验 req/region。

### M3（Major，口径/测试不实）`arrange_panels` 的 anchor 是 **客户区**（winfo_rootx/rooty/width/height），不是 m111/测试所称“真实锚点 (8,8,1036,1325)”的外框；legacy/plan 的“不压主窗”校验按客户区算，漏掉标题栏 31px/边框
- **位置**：`k3ii/ui/app.py:1438-1439`；`tests/test_ui_panel_layout.py:48`（注释“真实主窗外框近似”）；`_analysis/m111_v35_c2_responsive.md:42`（“真实锚点 (8,8,1036,1325)”）及 §3.2 CUA 行。
- **证据**：本机 Tk 的 `winfo_rootx/rooty` 返回客户区原点：由 C2 的 CUA bounds 与并列出的 panel CUA 位置反推 anchor=(16,39,1034,1293)：`plan_panel_positions((16,39,1034,1293), ITEMS, work=(0,0,2560,1392), gap=3, margin=2)` 恰为 `float(1053,39), controls(1571,39), body(1053,700)` → +7px 可见左边框 = CUA 的 (1060,39)/(1578,39)/(1060,700)；而测试用 (8,8,1036,1325) 得 (1047,8)/(1565,8)/(1047,669)，与真实不符。`winfo_width/height` 是 1034×1293，也不是 1036×1325。
- **影响**：当前 gap=3 使 tile_right 实际离外框右缘 9px、tile_left 约 2px，没有真重叠；但 `legacy_positions_valid` 的“不压主窗”以客户区为准——主窗标题栏（y 8..39）与左右 1px 边框不在被保护矩形内。若未来 gap 收紧到 0、或 legacy 的 left/below 边界更贴，校验会误判合法（外框重叠 1–2px/标题栏区）。m111 的“真实锚点”是错误陈述，测试没复现真实 CUA 位置。
- **建议**：从 `wm geometry` 的 x/y 或 `winfo_rootx()-?` 实测 chrome 得到 outer anchor（至少把 anchor 扩 `MAIN_CHROME` 或实测 ±）；测试用 (16,39,1034,1293) 重算应得 (1053,39,1571,39,1053,700)；m111 改为“客户区 anchor”并说明 CUA 偏移。

### M4（Major，交互风险；静态绑定链分析）compact 模式下滚轮在拨轮/参数值上会**同时改参数并滚页面**
- **位置**：`k3ii/ui/app.py:262` 新增 `self.root.bind("<MouseWheel>", self._on_scroll_mousewheel, add="+")`；`app.py:282-290` 不判断 `event.widget`；既有 `app.py:650,680`（拨轮 Canvas/值 Label）与 `app.py:925`（参数值 Label）的 `<MouseWheel>` 处理返回 `_turn_dial(...)`/`_step_param(...)` 的 bool（`_on_dial_wheel` 直接 return `_turn_dial`），**不是 `"break"`**。
- **为什么**：这些 Label/Canvas 的 bindtags 为 `(widget, 类, ".", "all")`（我的映射探针确认 `['…!label','Label','.','all']`）；Tk 只有返回 `'break'` 才停止后续 tag，因此 widget 处理完会继续走 `"."`（root）的滚动 handler。compact 的滚动宿主恰恰把拨轮/参数区（页面主要内容）放在可滚区，用户滚页面经过它们时会误改宿主示意参数/拨轮值。
- **证据边界**：我尝试 `event_generate('<MouseWheel>', delta=120)` 对该 fake 宿主未派发（映射与 withdrawn 都未触发 widget handler），故属**静态 bindtags 结论**，未在真实 CUA 输入下复现（C2 本就不含真实输入，C3 会做）。建议 C3 真实滚轮测试优先覆盖。
- **建议**：`_on_scroll_mousewheel` 中若 `event.widget` 命中拨轮/参数值/有自己 wheel handler 的控件则直接 return；或让这些 widget handler 在 compact 时返回 `"break"`（想保留滚动就改成只在空白区滚）；补一个 mapped Tk 的 `event_generate` 或 C3 SendInput 测试。

## 2. Minor

1. **m1 隐藏 Tk “actual”口径**：m111 §3.1 “actual 1034×1293/1034×672” 仅验证了 wm geometry；实际子控件未映射时全为 1×1（见 M2）。建议把“actual”改成“root.winfo_width/height”，并补 mapped 断言。
2. **“旧模式零影响”不严格成立**：`arrange_panels` 对所有模式无条件改 `work_area_for_root`（app.py:1444-1447）并把 legacy 改为工作区局部坐标+`legacy_positions_valid`（:1472-1478）；`open_panel` 的恢复 clamp 条件 `hasattr(root,'winfo_screenwidth')`（:1375-1381）在真实 root 的旧模式（如 --fwmenu + 面板）同样生效。fake root 无 `tk` 才回退 screen，所以旧 fake 测试保持。若声称“仅响应式模式启用”，应把 workarea/legacy 也按 `_responsive` 分支或文档改准确。
3. **极小工作区 cascade 的“全部限制在工作区内”不实**：`panel_layout.py:169-174` 用 `clamp_point` 对 > work 的面板只能贴左上、右/下溢出（如 320×240 下 controls 587×658）；状态栏文案（app.py:1487）却称“全部限制在工作区内”。`--sim-workarea` 最低 320×240 即可触发。建议文案改“左上角在工作区内/超出部分贴边”，测试写明。
4. **legacy_positions_valid 边界不够严格**：不验证 anchor 在 work 内、不验证 w/h>0；位置经 `int()` 截断（float 坐标可假合法）；`plan_panel_positions` gap 未拒绝负值（负 gap 下 tile_right `ax+aw+gap` 可压 anchor）。当前调用 gap=3..8、尺寸正整数，风险低；建议显式校验/测试。
5. **CLI 测试**：`test_ui_c2_responsive.py:175-198` 仅断言退出码/文案；未证明错误路径“未建 Tk/未读镜像/未启动引擎”（代码顺序确实在 import TkApp/启动 session 之前，静态成立）；末尾 `read_text` 断言源码字面量偏脆。另 `--ui-scale=` 空串被当 auto 放行（run_ui.py:169-188 仅非空才拦截），与 C1 修过的空 `--sim-workarea=` exit2 口径不一致（Nit 级）。
6. **Tk scaling 生命周期**：`app.py:244` 直接改共享 Tcl 解释器的 `tk scaling`，`close()` 不恢复；产品进程一次性退出无碍，但嵌入/同进程多 TkApp 或后续复用 root 的测试会残留缩放；现有测试每个场景单独子进程，掩盖了这点。建议保存旧值并在 close 恢复或注明仅单 root 进程。

## 3. Nit

- `_on_scroll_mousewheel` 用 `int(-delta/120.0)`：高精度滚轮 |delta|<120 被截成 0（不滚）；只接 Windows `<MouseWheel>`，无 Linux Button-4/5、无 Shift+滚轮横向（m111 已承认无 Shift）。
- 滚动条始终显示，即使内容小于视口；可接受但可加自动隐藏。
- `plan_responsive` 对 work < chrome+2margin（如 20×20）仍返回 outer 17×41、pos 8,8，必然越出；文档“保证整窗外框尽量落在工作区留白内”宜加“work 足够大时”。（--sim-workarea 最小 320×240 时 outer 仍在内。）
- `failed`: `pack_region` 对重复 id 的 items 会静默覆盖（size_map/pos），非产品路径。

## 4. 核对通过项（摘要）

- `pack_region`：1–3 面板全排列×行型，非负 gap/正 avail 下枚举可行方案，score=(面积,高,宽,稳定序)；截断 1104×973 失败/1105×973 通过；4+、空、0、gap<0 返回 None。
- `plan_panel_positions` 在 **anchor 位于 work 内** 时：tile_right/left 全在 work 内、互不重叠、不压 anchor；tile_work 互不重叠且全在 work 内；cascade 的左上角均在 work 内。720 组探针中 anchor 在 work 内的组合 0 违例。
- `legacy_positions_valid`：缺键/多键/负坐标/贴任务栏/互叠/压 anchor 都拒绝；边/角相接不算重叠；偏移 work 测试正确。旧 2560×1440 fake（anchor 293,108,1036,1325）→ legacy 列 (1337,10)/(1337,458)/(1337,778)，与旧行为一致；老 test_ui_panels 的伪造场景逻辑保持。
- `plan_responsive`：2560×1392→full 1034×1293/outer1050×1333/pos(8,8)；1366×728→compact 1034×672/1050×712/(158,8)；1024×768→992×712/1008×752/(8,8)；dpi 1.25 auto→full 类但 compact=true/eff1.25/pos(8,8)；1280×720 fit 1034×664 等 C1 数值不变。
- `run_ui`：非法 scale 在 import TkApp/读镜像/启动 session 之前 exit2；`--sim-workarea` 仅 ui-info 或 realscreen；非 auto ui-scale 需 realscreen；`--ui-info` 透传有效值。
- 三张 C2 截图与报告/README 数值相符；full 100% 主窗完整、无裁切，compact 125% 截图有标题“模拟工作区 1366×728”、状态栏“紧凑布局…；模拟工作区…；UI 缩放 1.25x”、纵/横滚动条可见；无“CUA 已真实滚轮/真实 125% DPI”的过度宣称（m111 §4 已写未做/未验）。
- 说明偏差集中在 M2/M3（“actual/真实锚点”的措辞）与 m2（旧模式零影响）；其余诚实边界（真实 125/150% DPI 未测、CUA 滚动 FOREGROUND_REQUIRED、极小屏可叠）已在 m111/入口/收口写明。

## 5. 建议处置顺序

1. 修 M1（几何不变量）+ 补 anchor 越出 work 的测试；2. 修 M4（滚轮冲突，C3 前必须）；3. 测试改 mapped（M2）+ anchor 用真实客户区/外框口径（M3）并改 m111；4. Minor 1–6 可随后。均**不阻断**当前 C2 gate 收据与进入 C3；若本阶段不修 M1，至少把“全部限制在工作区内”改为“anchor 在工作区内时”。

（复核者 reviewer-v35-c2；未执行任何写代码/测试/文档改动，本文件为唯一写入。）

---

## Addendum（复核 94b282e 修复；相对 95cbde6）

> 只读复核；未跑 pytest/gate（按 lead：修订后 gate 重跑中）。核对 `git diff 95cbde6 94b282e`（14 files +472/−145）、源码/测试/文档；重跑我的 840 组纯几何探针；对 Tk 探针用与前次同口径的 fake 宿主（未重复长任务）。

### 结论：**0 Blocker / 0 Major 剩余；M1–M4 全部闭环**（残留 Minor/Nit 见下，均不必阻断）

| 项 | 复核结果 | 证据 |
|---|---|---|
| **M1** anchor∩work / 逐窗在界 / 不压 anchor / anchor 外→tile_work·cascade | **闭环** | `panel_layout.py:154-216`：`anchor_eff=_intersect_rect(anchor,work)`，`_side_ok` 每窗 `_inside`+不与 `anchor_eff` 重叠；anchor 全外不走侧边。我的旧 720 组+扩展 840 组（含 anchor ±4000/±100000、部分越界 1200/1600、偏移 work、tiny/wide/tall、1–3 项）→ **BAD 0**；tile_right 96/tile_left 50 仅 anchor∩work 可用且均不压可见 anchor，tile_work 330 全在界不互叠，cascade 364 左上角在界。anchor=(4000,100,…)@2560×1392 与 (-4000,…)/(100000)/(−100000) 均→tile_work。 |
| 负 gap / 重复 id | **闭环（plan 层）** | `plan_panel_positions` gap=-1/margin=-1/重复 id 均 `ValueError`（探针确认）；`pack_region` 对重复 id 返回 None（与其它非法输入一致），不是 ValueError（见 Nit）。 |
| **M2** 隐藏 Tk 改已映射非平凡断言 | **闭环** | `tests/test_ui_c2_responsive.py:20-22` 改 `attributes('-alpha',0.0)`；新增 `canvas_mapped/content_mapped/canvas_wh/content_wh/xview_top/yview_top/content_item_w` 采集；断言 `canvas_wh>=990×600`、`yview_top[1]<0.95`、`after_bottom.yview[1]>=.999`、150% `content_wh>canvas+100` 且 `xview_top[1]<.90`、`after_bottom.xview[1]>=.999`、1024/full+1.25 也断言；与我前次 alpha=0 探针数值一致（1017×655、yview .586→1、xview .835→1）。不再存在 1×1 Canvas 平凡通过。 |
| **M3** 客户区 anchor 扩外框 + 真实 bounds/口径 | **闭环** | `viewport.expand_client_anchor((16,39,1034,1293),(16,40))==(8,7,1050,1333)`（探针）；`app.arrange_panels:1455-1458` 响应式时 `expand_client_anchor(client_anchor, MAIN_CHROME)`；`arrange_panels` 真实会话客户区 (16,39,1034,1293) 经 expand→(8,7,1050,1333)，tile_right 输出 float(1061,7)/controls(1579,7)/body(1061,668) → 与本机可见边框/偏移 +7px 后 **CUA 复测 new bounds float(1068,7)/controls(1586,7)/body(1068,668)** 完全一致；main(15,8,1036×1325) 不变；float/controls/body 全在 2560×1392 且互不叠、离主窗外框右缘 17px、彼此 3px。m111 §3.1/§3.2 已把“真实锚点”改为“客户区 anchor→保守外框”，测试 anchor 改 (16,39,1034,1293) 并断言精确 pos。 |
| **M4** 滚轮冲突 | **闭环（静态+单测）** | `app.py:660,690,935` 三个 widget `<MouseWheel>` lambda 现返回 `(handler(...),'break')[1]`；`app.py:287-293` root handler 对拨轮 Canvas/值 Label/参数值 Label 再 guard（my previous static bindtags 分析）。`tests:...test_m4_scroll_wheel_guard...` 直接调 `_on_scroll_mousewheel` 断言三类 widget 不调 `yview_scroll`、普通 widget 的 ±120/±20 映射为 ∓1/±1；源码静态断言 3 处含 `"break"`。**残留**：无 mapped 真实滚轮测试（我的 event_generate fake 探针不派发），C3 真实输入时仍建议覆盖确认。 |
| Minor：旧模式零影响 | **闭环** | `arrange_panels` 与 `open_panel` clamp 均加 `getattr(self,'_responsive',False)` 条件（`app.py:1381-1390,1455-1458`），非响应式走 client_anchor+screen 旧路；新测试非响应式 (-500,999) 原样，旧 fake 测试 `_fake_app` 无 `_responsive` → 旧路径；新响应式 `_fake_app` 显式 `_responsive=True` 且 anchor=(16,39,1034,1293)。achieve old 2560×1440 fake 仍 legacy；`_fake_app` 旧 tests 保持。 |
| Minor：cascade 文案 | **闭环** | 新文案「极小屏逐窗贴边（cascade_work；面板左上角在工作区内，超出工作区的超大面板允许贴边溢出…）」；tile_* 仍称「面板全部限制在工作区内」（实际用 `_side_ok`/final `_inside` 校验，真成立）；测试断言新文案。 |
| Minor：legacy 严格 | **闭环** | `legacy_positions_valid` 现拒非 int/负尺寸/重复 id/非整数坐标/anchor 不在 work 或非正；探针 `1105.0` → False, 旧合法 int 样本 True，越界 anchor False。注意：`arrange_positions` 结果本身均为 int，调用无误；`_boy` 旧测试 `good` 仍是 int。 |
| Minor：CLI 审计/空 scale | **闭环** | `run_ui.py:169-171` 空 `--ui-scale=` → 参数错误 exit2；新 `test_c2_invalid_cli_exits_before_engine_assets_or_tk` 以 import run_ui+audit hook 断言 rc=[2,2,2]、tkinter/PIL/unicorn/k3ii.ui.app/session/input 全未 import、无镜像资产 open；删掉原 read_text。 |
| Minor：Tk scaling 恢复 | **闭环（代码）** | `app.py:244` 记 `_tk_scaling_before`；`close()` 在 `root.destroy()` 前恢复（:1844-1849）。未做“close 后同进程再开 root”实测（m111 已注明仅代码审查/静态覆盖）——套件每场景独立进程，可接受。 |
| Minor：高精度滚轮/重复 id | **闭环** | `_on_scroll_mousewheel` 对 |delta|<120 映射 ±1 格；`plan_panel_positions`/`pack_region`/legacy 拒重复；单测覆盖 delta=±20。 |

### 仍余（均 Minor/Nit，不阻断）

- **N-A（Nit）** `pack_region` 对重复 id 返回 `None` 而非 `ValueError`；lead 消息“负 gap/重复 id ValueError”只对 `plan_panel_positions` 成立（plan 层先 raise）。与 `pack_region` 其它非法输入返回 None 自洽，不算缺陷；文档若泛指两函数可注明。
- **N-B（Nit）** `expand_client_anchor` 用固定 `MAIN_CHROME=(16,40)` 的 8/32/8 拆分；本机 96 DPI 实测实际 chrome≈2×32/偏移 7，扩出 (8,7,1050,1333) 保守覆盖可见外框；但真实 125/150% DPI 下 OS 标题栏可能更宽（未测，m111 已如实声明）。若日后 claim 支持真实高 DPI，需按实测 chrome 动态扩。
- **N-C（Nit）** M4 的根因断言是源码 `read_text` 静态计数 3 处 `"break"` + 直接调 handler；没有 mapped Tk 的 `event_generate`/真实输入回放（我上次 fake event_generate 也未派发）。建议 C3 用真实滚轮确认“拨轮改值不再滚页”。
- **N-D（Nit，测试时序）** alpha=0 映射探针依赖 `sleep(0.45)` 等 canvas 实际布局；在慢机器/高负载 gate 下可能偶发 canvas_wh 读早（当前 focused 181 passed 说明本机通过）。可在断言前 `root.update_idletasks()` 轮询至 canvas_wh>1/超时，降低抖动。
- **N-E（Minor 残留，可接受）** 真实 125/150% DPI、多显示器、真实 OS 缩放、CUA 滚动未验（与初轮一致，m111/入口/收口已写明）；C3 负结果（FOREGROUND_DENIED）已入 m112 日志，未过称。

### 修复后的关键数值复核（纯/算术）

- `expand_client_anchor`: (16,39,1034,1293)+MAIN_CHROME → **(8,7,1050,1333)**；compact client (166,39,1034,672) → **(158,7,1050,712)**（work 1366×728 内）。
- 新 fake `_responsive` 2560×1392：float (1061,7)、controls (1579,7)、body (1061,668)；CUA 复测 float(1068,7)、controls(1586,7)、body(1068,668)；均与 expand+gap3 算术吻合。
- 我的 840 组纯几何：0 违例（此前 720 组 283 违例）。

**Addendum 结论：M1–M4 闭环；0 Blocker / 0 新 Major；余 N-A~N-E 为 Nit/Minor 残留（不阻断 C2 收据/C3）。**