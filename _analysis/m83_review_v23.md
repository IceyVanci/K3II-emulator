# m83 · v23.0 独立复核（reviewer-v23，只读）

- 时间：2026-12-19 02:2x（UTC+8）
- 基线/工作树：`F:\gfx100s-emulator\pentax`，HEAD `8abbe251`（v22.0），工作树未提交；本轮唯一写入：本文件。
- 实际执行：`pytest tests/test_ui_hostparams.py tests/test_ui_hostdials.py -q`（Python313 + `PYTHONPATH=_analysis/sandbox_shim`、`TEMP=_analysis/refs/pytest_tmp_gate`，`-p no:cacheprovider`）→ **16 passed**；`pytest tests --collect-only -q` 各文件计数求和 **552**；只读 Python 探针复现下述行为并计算 4 屏默认 hash。**未跑全量 gate / `tests/test_ui_realscreen.py` 31 项 / check_all / verify_evening / clean-clone**（避免与后台 gate 冲突）。
- 结论：**未发现 Blocker**。发现 1 个 Major（可达路径与文案/文档契约不一致）、3 个 Minor、若干 Nit。

## 1. 发现（按严重度）

### Major — M1：拨轮目标指向 `exposure_mode` 时旋转拨轮，不套用 E-Dial 模式默认表
- 位置：`k3ii/ui/hostdials.py:114-119`（`turn` 直接 `params.step(k, delta)`）；`k3ii/ui/realscreen.py:1623-1632`（只有 `adjust_host_param` 在 `key=='exposure_mode'` 时调 `apply_mode_defaults`）；`k3ii/ui/app.py:568-591`（`_turn_dial → turn_host_dial` 直达 `HostDials.turn`）。
- 证据/复现（已实测）：`src.assign_host_dial('front','exposure_mode'); src.turn_host_dial('front',1)` → `exposure_mode=='Sv'`（changed），但 `target('front')=='exposure_mode'`、`target('rear')=='aperture'`；按 `MODE_DIAL_DEFAULTS['Sv']` 应自动变 `front=None / rear='iso'`。
- 为何是 Major：`hostdials.py:6-7` 允许把拨轮指派到 16 项含 `exposure_mode`；帮助文案（`realscreen.py` `REALSCREEN_KEY_LEGEND` 末行）与 m82 第 22 行写「曝光模式：拨轮目标按手册 A4 … 默认表自动套用」，未限定只限参数台路径。
- 建议：在 `RealStatusSource.turn_host_dial`（或 `HostDials.turn`）对 `target=='exposure_mode' and changed` 后也调用 `apply_mode_defaults()` 并补测试；或者明文限定「仅参数台改模式时自动套用」并同步帮助/m82。

### Minor — m1：单键 `reset_host_param('exposure_mode')` 不回套 P 默认；`reset_host_params()` 才回套
- 位置：`realscreen.py:1634-1636` vs `1638-1644`。
- 复现（已实测）：`adjust_host_param('exposure_mode', 2)`（P→Tv，目标 front=shutter、rear=None）→ `reset_host_param('exposure_mode')` 返回 True、模式回 P，但目标仍为 `front=shutter / rear=None`；而 `reset_host_params()` 路径会得到 `front=shutter / rear=aperture`。
- 建议：单键重置 mode 时也走同一后置钩子；或文档写明单键重置只清值、目标另用「拨轮目标复位/套用」。

### Minor — m2：仅改过拨轮目标（未改任何参数）时，「恢复手册示例（全部 16 项）」返回 False 且不复位目标
- 位置：`realscreen.py:1638-1644`（`if not changed_keys(): return False` 早退，`apply_mode_defaults('P')` 永不执行）。
- 复现（已实测）：`cycle_host_dial_target('front', 1)`（front: shutter→aperture，参数全默认）→ `reset_host_params()` 返回 False，目标仍 `aperture/aperture`。m81 第 15 行/m82 第 25 行写「恢复手册示例：重置 16 值 + 拨轮目标随 P 默认」，只对「有参数被改」成立。
- 建议：把 `apply_mode_defaults('P')` 移到早退之前并计入返回值，或保持语义但在 m81/m82/状态栏写明「仅参数被改时」并补该回归测试。

### Minor — m3：「点轮心=重置」实际是「拨轮 Canvas 上任意位置无水平位移松手即重置」
- 位置：`app.py:540-566`：`_dial_drag_start` 只记 `x`；`_dial_drag_move` 只看 `dx`；`_dial_drag_end` 在 `not moved and steps==0` 时调 `_reset_dial_value`。无半径/圆心命中判定，也不看 dy。
- 证据：代码路径直接可推；测试（`test_ui_hostdials.py:221-256`）只模拟了 `x=56/58` 的轮心点击，未覆盖边缘点击/纯纵向拖动。后果：点轮盘外环（如 (10,10)）会误重置；纵向拖动若 |dx|<4 且未跨 16px 步进也触发重置。
- 建议：在 `_dial_drag_start` 记录 y 并校验到圆心 (56,56) 半径（如 ≤20px）才允许「轮心重置」；同时用总位移阈值取代仅 dx 判 moved；补边缘点击/纵向拖动测试；或把文案改成「轻点轮盘=重置所控参数」。

### Nit
- n1 `hostparams.py:125` `LIVEVIEW_SHARED` 仅被测试断言（`test_ui_hostparams.py:103`），生产代码 `liveview_overrides()`（`hostparams.py:188`）自己硬编码 8 键元组，二者可漂移；该常量与断言给人「映射由它驱动」的错觉。建议由单一常量派生或删常量/断言。
- n2 `test_ui_hostparams.py:107` `assert hp.rows() == hp.rows()` 恒真，无信息量。
- n3 `app.py:714-727` `try` 同时包住 `ttk.Notebook` 构造与全部 tab 填充；若建到一半抛异常，fallback 会把所有 cell 再 `grid` 进 `param_frame`，但已建的 Notebook（含已加 tab）仍留在布局/`_param_labels` 被后写覆盖。常规「无 ttk」在构造处即抛、fallback 正常；建议只把 Notebook 构造放 try 内，或在 except 里 `nb.destroy()`。
- n4 滚轮只绑定在 Canvas 与数值 Label（`app.py:441,471`），在目标 ◀/▶、按钮或标题上滚轮不旋转；纯 UX 小缺口。
- n5 `_turn_dial` 在端点/未指派时返回 False 且不刷新/不提示（与 `_step_param` 一致）；可接受。
- n6 m80 第 42 行把外部用户/桌面操作截图标为「CUA 截图」，但同段/第 43 行与 m81 第 33 行明确写了「非我方输入/外部真实交互」。措辞易被二次引用成「我方 CUA 实点」；当前报告本身未冒充，最终收口引用时须保持「外部交互证据 ≠ 我方自动 CUA 实点」。

## 2. 数字/诚实性核对（对照源码与实测）

| 声明 | 复核 |
|---|---|
| 16 项 / 5 组 [5,2,4,3,2]，顺序与 `PARAM_ORDER`、`MODE_DIAL_DEFAULTS` 8 键一致 | 源码与测试通过，实测 16 passed |
| focused 47 = realscreen 31 + hostparams 8 + hostdials 8 | 我实跑 hostparams+hostdials = **16 passed**；realscreen 31 未由我复跑（m79/m81/m82 自报 31） |
| collect **552** | 已核实：`pytest tests --collect-only -q` 各文件计数求和 = 552；未跑全量 |
| 默认渲染逐字节不变（v22→v23） | 本机 `_has_win_font()`=True；实测 sha256：status `efca484d9370…77fa`、liveview `c17401466729…2d59`、select `714bd8c72b58…83a8`、panel `e0759a4e8bcd…1c60`（另有 panel_lv/panel_c 常量未单独算）＝ `test_ui_hostparams.py:184-189` 断言值；status/lv/select/panel 同值见 HEAD 的 m59/m56/m73/m76 等报告。注意：golden hash 现在是 **v23 新增**（HEAD 测试无 hash 常量），且只在有 Windows 字体时断言；无字体环境仅同代码相等，诚实边界 m79 已写明 |
| 默认值语义 | `STANDBY_EXAMPLE`/`LIVEVIEW_EXAMPLE` 原文未改；`PARAM_SPECS` 默认值与 Status 屏显现一致（exposure_mode P、shutter 1/4000、aperture F 5.6、iso 12800、ev +1.0、metering SPOT、focus AF.S、wb AWB、wb_fine WB G1 A1）；7 个非独立字段只在 changed 时画注记，默认不画 |
| GFX 普查主数字 | 独立实测 `gfx100s-emulator-main`：`.kt` **969** 文件、`Long` 合计 **16,397,737 B**、test `.kt` **479**，与 m78/计划一致；行数我用 `Get-Content \| Measure-Object -Line` 得 294,118（m78 用 ReadAllLines 得 312,891，差异应为空行计数口径，未逐文件复算）；`@Test` 534、36 actions、6 presets 等未由我独立复核 |
| 「参考 GFX」≠「达到 GFX」/宿主演示边界 | 计划 m78 第 93-99 行、源码 docstring、UI 文案、状态栏、帮助均一致标注宿主演示/非固件；未发现把宿主演示写成固件或完成度写成达到 GFX 的 overclaim。仅 M1/m1/m2 属行为与文案/报告不一致 |

## 3. 仍然存在的不确定性 / 未验证
- 全量 pytest、`check_all.py`、`verify_evening`、clean-clone 未跑（由 lead 后台 gate 覆盖）；552 只是收集数不是通过数。
- `tests/test_ui_realscreen.py` 31 项与 m80 所说隐藏 Tk smoke 未复跑；真实 Tk 布局/字体/滚动条/窗口高度与 `docs/images/k3ii-realscreen-window-v23-*.png` 未目视复核 → 「显示重叠/字体回退」在 Tk 真窗仍未被我验证（仅有代码层评估：dial 区 112px 高 + Notebook + 16 键 + 帮助在 798×540 窗口中可能偏挤，需要真窗截图确认；PIL 渲染无自动像素测试覆盖注记与控件重叠）。
- 无 UI 自动像素测试：Status 注记为 7pt、x=132 起折行，`_wrap_host_note` 的 2–3 行在真实字体/回退下是否压到内容仅靠实现注释，未目视。
- `render_status` 的 `exposure_mode` 多字符缩放（Sv/Tv/Av/TAv）与 LV 顶栏 `LIVEVIEW_WB_SHORT` 是否与相邻图标重叠未目视。
- 「默认渲染逐字节不变」仅在 Windows 字体环境成立并有 hash 锁定；跨平台/无字体环境不做字节锁定（符合报告表述）。
