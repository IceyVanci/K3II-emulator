# m45：真机显示路线 A 落地（K-3 II 状态屏 · 手册版式复刻）+ 点击按键的实测记录（2026-12-16 18:3x–18:5x）

> 用户：无实机；「三条路线你自己进行分析选择」「可以使用电脑操作功能点击按键推测实际功能」。
> 本报告：① 用真鼠标点击做的按键行为记录 + 哪些是宿主不是固件；② 选路线 A 的理由与落地；③ 验证。

## 0. 选择：路线 A（手册版式复刻）

- **A（选）**：按官方手册 p.12 的 Status Screen（26 字段）画「K-3 II 状态屏」；DISP 切 Control Panel（p.14，28 字段）。
  可立即做、可验证、可回滚；仍**明确标「宿主绘制 · 手册示例值 · 非固件像素」**。
- **B（不选）**：直调固件自己的 UI —— 60M 条 0 命中 14 个界面站点；没有入口、不确定性太大。留作将来。
- **C（并入）**：手册示意图已抽在 `_analysis/refs/pages/`（p10–p21），本复刻的版式依据就是它。

---

## 1. 点击按键：实测记录（真鼠标，不是程序里直接调）

### 1.1 怎么点进去的（方法）

- CUA `window.click`（Tk 窗口，dispatched=true）**三次都无效**：CUA 截图 hash 不变、`_analysis/frame_ui.png` mtime 不变。
- CUA `useSystemInput:true` 的 click 被 `USER_ACTIVE`（刚有用户输入）挡下，未派发。
- 成功路径（真系统鼠标）：`user32.SetForegroundWindow(hwnd)` 返回 1 → `SetCursorPos(screen)` → `mouse_event(2/4)`。
  屏幕坐标 = CUA 窗口 bounds 原点 + 该窗口截图内坐标；`WindowFromPoint` 复核命中 Tk 子窗口。
- 每次点击后读 `_analysis/frame_ui.png`（384×288，6 行 × 48 px）的白色高亮行 → 判定选中项：行号 1–4 = 4 个条目；
  mtime 变了 = 页面真的重画了。

### 1.2 观测（窗口 742×689 @ (75,108)；按钮中心 y=577；x=106/211/316/421/526/631）

| 点击 | 位置 | 观测 | 证据 |
|---|---|---|---|
| **S1 半按** | 211,577 | 根页 World Time → 进入子页 `.. > World Time`（Destination 高亮） | 18:32:29 frame 更新，截图 |
| **S2 全按** | 316,577 | 子页 → 返回根页，原选中 World Time 保留 | 18:32:53 白色行=2 |
| **MENU**（=KEY90） | 526,577 | 选中项**上移**：World Time → Date Format | 18:32:55 白色行=1 |
| **MENU** 再点 | 526,577 | 再上移（循环）：Date Format → Text Size | 18:32:57 白色行=4 |
| **KEY91** | 631,577 | 选中项**下移**（循环）：Text Size → Date Format | 18:33:00 白色行=1 |
| **DISP**（=KEY8F） | 421,577 | **无页面动作**（frame mtime 没变） | 18:33:00，行不变 |
| **AF** | 106,577 | **无页面动作** | 18:33:00，行不变 |

### 1.3 这些说明了什么（重要，别读错）

* 以上「上移/下移/进入/返回/无动作」是 **`--camera` 宿主菜单演示** 的旧「推测」绑定：
  `fwmenu.FirmwareMenuSource.KEYMAP = {"KEY90": -1, "KEY91": +1}`、`ENTER_KEY="S1"`、`BACK_KEY="S2"`。
  **不是真机功能，也不是固件行为。**
* 固件层面：UI 的 `_on_key_click` 走的是 `bridge.tap(name, 2)`；`InputBridge._tap_worker` 只调 `pad.collapse(mode=2)`，
  mode 2 只读 GPIO 0x91 → 只更新 byte5.bit7。⇒ 只有 KEY91 的点击能让折叠位 7→0→1；
  点 AF/S1/S2/DISP/MENU 时折叠结果 bit7 都是 1（不动）——所以界面上「按 SK1 进入子页」只是宿主菜单在动，固件位没动。
* **正名之后，旧绑定读起来是矛盾的**：MENU 键在「上移选中项」、S1 半按在「进入子页」。
  → 本轮未改 `--camera` 的旧菜单交互（它一直标着「键语义是推测/界面行为」）；已在 m44 写明正名，
  下一步应把菜单导航交给**真实的四向键 4WL/R/U/D + 4WOK**（24 位矩阵位）并把 MENU 只当开关菜单（需 InputBridge 支持矩阵键）。
* 对「按键实际功能」的结论仍以固件开关名 + 手册为准（m44 §1）：
  AF=AF 按钮；S1=SWS 快门半按；S2=SWR 快门全按；KEY8F=DISP；KEY90=MENU；KEY91=0x21 未命名。

---

## 2. 路线 A 落地：`k3ii/ui/realscreen.py` + `run_ui.py --realscreen`

### 2.1 内容

- `render_status()`：480×320 的 K-3 II **Status Screen** 复刻，按手册 p.12 的字段与示例值：
  `P / USER1 HYPER / 1/4000 / F 5.6 / ISO 12800 / EV +1.0 / SPOT / AF.S / AWB / WB G1 A1 / RAW 12345 / JPEG 12345 / 2000`；
  EV 条（-5..+5 刻线 + 中央三角）、AF 点框、电池、Wi-Fi、GPS、LOG 等小图标（PIL 画）。
- `render_panel()`：480×320 的 **Control Panel** 复刻（手册 p.14 的 28 个字段名 → 4×7 格，1–28 编号，值位 `--`）。
- `RealStatusSource`：`kind=image / cheap=True / caption`；**DISP（内部键名 KEY8F）** 在 Status Screen ↔ Control Panel 间切换，
  caption 随之改（app `_on_capture` 新增 caption 更新）。其它 5 键在本复刻页不改页（返回 False）。
- 全部像素由 PIL 画，**不 import unicorn / 不碰 Cpu**（零补丁/固件零改动基线不动）。
- 预览图已入库：`docs/images/k3ii-realscreen-status.png` / `docs/images/k3ii-realscreen-panel.png`（480×320）。
- 诚实标注常驻：
  - 状态屏 caption：`背屏：K-3 II 状态屏 · 按官方手册 p.12 版式复刻（宿主绘制 · 数值为手册示例，非固件像素）`
  - 控制面板 caption：`背屏：K-3 II 控制面板 · 按官方手册 p.14 版式复刻（宿主绘制 · 数值为手册示例，非固件像素）`

### 2.2 接线

- `run_ui.py`：新增 `--realscreen`；优先级在 `--fwmenu` / `--fwtext` 之前（可配 `--body`）。
  `screen_box=(480,320)`（3:2，1:1 像素，不抽样）；状态行模式文字标明「真机显示（路线A）」。
- `--selfcheck`：新增第 4 个屏幕源「真机状态屏（手册版式复刻）」→ 4 个 [OK]；exit 0。
- `tests/test_ui_realscreen.py`（5 条）：渲染 480×320、示例值 info 标记、DISP 两页切换 + 其它键不切、
  不碰 machine（源码断言）、run_ui 接线、手册字段数 26 / 28。

### 2.3 实测

- 渲染并看过：`_analysis/refs/realscreen_preview/k3ii_realscreen_status.png`（480×320）
  与 `..._panel.png`。
- 窗口实测（`run_ui.py --realscreen`，PID 3044）：窗口显示状态屏、底部 caption 正确；
  真鼠标点 DISP → **Control Panel 出现，caption 变成 p.14 控制面板**（截图 f163…）；
  （窗口宽 800→701 是 Tk 因 caption 文本变短重算请求宽度，非错误）。
- `run_ui.py --selfcheck`：4 源全 [OK]、exit 0。
- `pytest tests/test_ui_realscreen.py`：**5 passed**（0.15 s）。

---

## 3. 诚实边界（这一轮新增的）

1. `--realscreen` **不是固件 UI**：是宿主按手册版式画的复刻，数值是**手册 p.12 示例**，不是机内参数。
2. 手册 p.12 示意图是灰度缩略图；复刻是**近似版式**（480×320 / Arial / 简化图标），非像素级还原，也不是真机截图。
3. DISP 切页 = 按固件开关名「DISP=显示切换」做的**界面行为演示**；DISP 是否就是手册 INFO (G) 仍未实机证实。
4. `--camera` 的旧菜单键绑定（KEY90 上移 / KEY91 下移 / S1 进 / S2 回）仍在，**与正名冲突**；未改。下一步：接矩阵四向键 + OK。
5. 0x91/0x21 名字仍未知；无实机可验。

## 4. 复现

```powershell
$PY = 'C:\Users\16454\AppData\Local\Programs\Python\Python313\python.exe'
& $PY run_ui.py --realscreen          # 真机状态屏（DISP 切控制面板）
& $PY run_ui.py --selfcheck           # 4 个屏幕源全 OK
& $PY -m pytest tests/test_ui_realscreen.py tests/test_ui_keylabels.py -q
& $PY k3ii\ui\realscreen.py _analysis\refs\realscreen_preview
```

---

## 5. 更正块（m46，2026-12-16 20:3x–20:5x）

以下不删改上文旧观测（它们是 m45 当时的事实），只补后续：

- §1.2/§1.3 的旧绑定（KEY90 上移 / KEY91 下移 / S1 进入 / S2 返回）是当时 `--camera` 的宿主演示绑定；**m46 已全部删除**。现在 `--camera/--fwmenu`：4WU 上移 / 4WD 下移 / 4WOK 确认进入 / MENU(KEY90) 在菜单中返回上一级；4WL/4WR 及其他键不动作。键名=固件 CSwitchTestMode 名（4WOK/4WL/4WR/4WU/4WD），动作依据官方手册 PDF p.11（见 `_analysis/m46_matrix_menu_keys.md` §2）。
- §1.3 的「固件折叠只动 bit7=KEY91」是当时 UI 一律 `bridge.tap(name, 2)` 的结果；m46 起直读键只走已接通快路径：S1→mode 3（byte5.bit4）、KEY91→mode 2（byte5.bit7），AF/S2/DISP/MENU 不再假折叠（状态栏如实提示）。矩阵导航键另走固件采样 0x0209BFE8（`InputBridge.tap_matrix`）。
- §3 边界 4「旧菜单键绑定仍在」已不成立（m46 修掉）。
- 真机显示路线 A 的后续审计/建议见 `_analysis/m47_routea_manual_next.md`（PANEL_ITEMS 与手册 PDF p.14 的 28 项不符等；尚未落地）。

## 6. 追记（m48–m54，2026-12-17）

- m48：PANEL_ITEMS 换手册 28 项原文、STATUS #3/#26 补全、caption 页码双标、Control Panel 改称宿主字段索引格（非手册版面）、删右下重复电池（见 `m48_routea_corrections.md`）。
- m49：加第三屏 Shooting Info Display selection；KEY8F 三态循环（`m49_info_select_screen.md`）。
- m50：加 Live View（占位画面 + 26 字段 HUD）与 LIVE 宿主演示键（`m50_liveview_screen.md`）。
- m52/m53：Panel 折行不截短、Status 按 p.10 图修 + `STATUS_LIST_ONLY`（`m52_panel_wrap.md`、`m53_status_polish.md`）。
- **m54**：`docs/images/k3ii-realscreen-*.png` 已按最新渲染重生成（四屏 + 合图 `k3ii-realscreen-four.png`）；本报告 m45 时点的旧截图/旧页码/旧版式描述保留为历史。生成脚本 `_analysis/m54_refresh_realscreen_previews.py`。
