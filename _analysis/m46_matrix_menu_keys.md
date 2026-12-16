# m46：全量 500 的干净 summary + 四向键/4WOK/MENU 接管 --camera 菜单（2026-12-16 20:0x–20:4x 本机）

> 接手动作：先取迁移交接 §7-1 欠的「全量 500 干净 summary」，再做 §7-2「修 --camera 旧菜单键绑定与正名冲突」。
> 数字均为本机实测；并行只读调查另见 _analysis/m47_key_unknown_probe.md、_analysis/m47_routea_manual_next.md（未改源码）。
> 本报告写于 2026-12-16 20:40–20:5x；收尾依据用户 20:39 的「收尾当前任务，汇报进度，整体暂停」。

## 0. 一句话

- **全量 500**：先撞到本会话 DSH 沙箱的 tmp_path PermissionError（24 errors），定位为沙箱里 os.mkdir(mode=0o700) 造出的目录连本进程都读不了；用工作区内 TEMP + sitecustomize 小垫片绕过（不改项目源码/测试）后：**499 passed, 1 skipped, 1 warning in 388.13s**；`check_all.py`（不带 --fast）**四项全通过，421.5s**（20:29:28）。顺带让 check_all 全绿时也打印 pytest 摘要行（61f82d8）。
- **m46 代码**：`--camera/--fwmenu` 菜单导航旧绑定（KEY90 上移 / KEY91 下移 / S1 进入 / S2 返回）全删；改成 **4WU 上 / 4WD 下 / 4WOK 确认进入 / MENU(KEY90) 返回上一级**（键名=固件 CSwitchTestMode 名；动作=官方手册 PDF p.11 原文）。按键条新增 5 个矩阵导航键（第二行），`InputBridge.tap_matrix` 走固件采样 0x0209BFE8 读 press/release 边沿。直读键只走已验证快路径（S1→mode 3、KEY91→mode 2），其余 4 键不假折叠。
- **测试 500 → 510**（新 tests/test_ui_matrix_keys.py 10 条；改 test_ui_fwmenu / test_ui_keylabels）。聚焦 127 passed；collect 510；--selfcheck 4 源全 OK；check_all --fast 33.4s 四绿；consistency 全一致。
- **实点**：只拿到 1 次干净观测（20:37:58 真鼠标点 4WD，白行 1→2，frame mtime 更新）。随后桌面被用户/系统换窗换位，固定坐标点击失准（不计入结论）；完整 11 键实点复核 **未完成**，待桌面空闲重测。

---

## 1. 全量 500 的干净 summary（迁移交接 §7-1）

### 1.1 第一次全量 check_all：失败，原因不在代码

- 20:04:26 启动 `_analysis/check_all.py`（不 --fast；用 tools.pwsh run_in_background 脱管 ps1；更早的 Start-Process 外层进程被 harness 在调用结束时收走）→ **20:11:43 结束：pytest 全量 FAIL（402.9s），其余三项 OK**。check_all 成功才打摘要，失败只打尾部（faulthandler 堆栈），细节被吞。
- 20:11:43 直接单跑 `pytest tests -q -o addopts=`（日志 `_analysis/full_pytest_summary_20261216_2008.txt`）：**475 passed, 1 skipped, 24 errors in 409.09s**。24 个 error 全是 tmp_path fixture setup：
  `PermissionError: [WinError 5] ...Temp\dsh-WE3q2g\pytest-of-16454`。
- 根因（本机实测）：本会话文件策略是 workspace-write 沙箱（迁移交接时写的是 danger-full-access）。在这个沙箱里 Python 的 `os.mkdir(path, mode=0o700)` 造出的目录连创建它的进程 `os.scandir` 都 PermissionError；`mode=0o777/0o755` 正常（实测 d700 失败、d777/755 成功）。pytest 的 TempPathFactory.getbasetemp 硬编码 `mkdir(mode=0o700)` → 所有 tmp_path 用例 error。**不是 m44/m45 代码问题**；同一工作树在绕过环境下 499 passed。
- 绕过（不改项目源码/测试；垫片在 gitignored `_analysis/refs/sandbox_site/sitecustomize.py`）：os.mkdir 忽略显式 mode、按 0o777 创建（继承 ACL）；`TEMP/TMP=_analysis/refs/pytest_tmp_gate`；`PYTHONPATH` 加垫片目录。脚本 `_analysis/refs/full_gate_20261216_2023.ps1`。
- 干净结果（20:29:28；日志 `_analysis/gate_full_20261216_2023.txt`）：

```
  [OK  ] pytest 全量                       388.8s
         pytest 摘要：499 passed, 1 skipped, 1 warning in 388.13s (0:06:28)
  [OK  ] 严格基线 verify_all                  20.9s
  [OK  ] LV 回归 verify_lv                  11.0s
  [OK  ] 文档一致性 consistency_check           0.7s

四项检查：全部通过，总耗时 421.5 秒
```

  这是 m44/m45 之后（交接 §7-1 欠的）第一份全量 500 的干净 passed 记录；1 skipped = 按环境跳过那条（既有）。
- 顺手改 `_analysis/check_all.py`（提交 61f82d8）：全绿时也打印含 `N passed|failed|errors|skipped` 的 pytest 摘要行（成功时原先会被吞，正是 §7-1 的坑）；失败路径照旧打尾部。

### 1.2 给下一棒的环境提醒

- 本会话 `TEMP=C:\Users\16454\AppData\Local\Temp\dsh-XXXX` 带 Everyone Deny DeleteSubdirectoriesAndFiles；Python 3.13 在该环境 `mkdir(mode=0o700)` 造出的目录无法读/列（PowerShell icacls 都 Access denied）。
- 因此本会话里裸跑全量 pytest 会出现 24 个 tmp_path errors；需用上面的 shim + 工作区内 TEMP（或把会话切到完全权限）。未改任何测试/源码来迁就。
- 既有 warning：`.pytest_cache` 与两个 `pytest-cache-files-*` 目录 ACL 拒绝（历史遗留，git 仅告警），不影响结果。

---

## 2. m46 代码改动

### 2.1 键名 / 键义证据

- 固件名（CSwitchTestMode，`d_keysemantics.md` §3）：0x00=4WOK、0x01=4WL、0x02=4WR、0x03=4WU、0x04=4WD（group0 位 0..4；新测试逐项回镜像 0x020BE3F0 核）。
- 官方手册 PDF p.11（印刷 p.9）原文（`_analysis/refs/k-3-2.txt` 第 470–490 行）：
  - "m OK button (E): When a menu or the control panel is displayed, press this button to confirm the selected item."
  - "o Four-way controller (ABCD): ... When a menu or the control panel is displayed, use this to move the cursor or change the item to set."
  - "p MENU button (F): Displays a menu. Press this button while the menu is displayed to return to the previous screen. (p.19)"
- 「4WU/4WD = 列表上/下」是固件名 U/D + 手册四向键语义的对应推断；真机矩阵物理行列仍未解（d_keysemantics §5）。

### 2.2 文件改动

| 文件 | 改动 |
|---|---|
| k3ii/host/keypad.py | 新增 `MATRIX_KEYS = {"4WOK":(0,0),"4WL":(0,1),"4WR":(0,2),"4WU":(0,3),"4WD":(0,4)}`（来源注释；旧「不编名字」注释改正） |
| k3ii/ui/keylabels.py | 新增 `NAV_KEY_ORDER=(4WU,4WD,4WL,4WR,4WOK)`、`MATRIX_LABELS`（4WU 上 / 4WD 下 / 4WL 左 / 4WR 右 / 4WOK）、`FWMENU_KEY_ORDER=KEY_ORDER+NAV_KEY_ORDER` |
| k3ii/ui/input.py | 新增 `DIRECT_KEY_MODES={KEY91:2,S1:3}`；`InputBridge.samples` 计数；`tap_matrix(name)`/`_matrix_tap_worker`：清 0 基线采样 → 置位采样 → 清 0 采样（3 次固件 0x0209BFE8），读回 press/release；不写 13 字节状态、不置 dirty |
| k3ii/ui/fwmenu.py | 模块文档 / KEY_SEMANTICS_NOTE 改 m46 口径（手册 p.11 + 未验证/推断） |
| k3ii/ui/screen.py | FirmwareMenuSource：`MOVE_KEYS={4WU:-1,4WD:+1}`、`OK_KEY="4WOK"`、`MENU_KEY="KEY90"`；删 KEYMAP/ENTER_KEY/BACK_KEY；handle_key 新语义（4WOK→enter()，KEY90→back()，4WL/4WR/S1/S2/KEY91/AF/DISP 均 False） |
| k3ii/ui/app.py | TkApp 新增 `key_order` 参数（默认 6 直读）；_draw_keys 按 key_order 排（6 列自动换行）+ MATRIX_LABELS；`_press_key` 分发：矩阵键→tap_matrix；直读键查 DIRECT_KEY_MODES，没有则 `_on_direct_without_fold`（不假折叠、只走界面动作）；`_on_matrix_tap`：只有采样同时报 press+release 边沿才调 screen.handle_key 并 capture；_on_body_click 改走 _press_key（_pending_shutter 只在键已映射时置位，顺带修 top.shutter 未映射却留 pending 的老问题）；_on_tap 仅 KEY91 再转拨盘刻度（纯装饰） |
| run_ui.py | --fwmenu/--camera 传 `key_order=FWMENU_KEY_ORDER`、`key_box=(640,132)`；帮助/模式文字改新键名；文档串更新（旧 KEY90/91 字样清除） |
| tests/test_ui_matrix_keys.py（新，10 条） | 键名/位回镜像表；标签；DIRECT_KEY_MODES；FakePad 钉 3 次采样序列；未知矩阵键 KeyError；恢复真 CPU 后 tap_matrix 5 键 press/release 边沿（4WU bit3、4WOK bit0、4WD bit4、4WL bit1、4WR bit2）；旧绑定已删；语义标注；app/run_ui 接线静态断言 |
| tests/test_ui_fwmenu.py、test_ui_keylabels.py | 旧绑定用例改新绑定（4WU/4WD/4WOK/KEY90）；标注文字断言；app 标签静态断言更新 |

### 2.3 行为变化（诚实）

- `--camera` 点 4WU/4WD：选中上/下移；4WOK：有子页则进入（根页 4 项都有子页）；MENU：子页返回根页；根页按 MENU 不动作；4WL/4WR：只走固件采样，不动作。
- 直读键点击（界面/机身）：S1→`bridge.tap("S1",3)`（真固件 mode 3：byte5.bit4 0→1）；KEY91→`bridge.tap("KEY91",2)`（真 mode 2：bit7 0→1）；AF/S2/DISP/MENU 不再一律调 mode 2 假装折叠——状态栏明说「无已验证的固件折叠快路径；只走界面动作」。
- 机身映射：back.menu→MENU（--camera 里等价按 MENU）、back.af→AF（只界面动作）、front.release→S1（mode 3 折叠 + 既有快门三处联动）；top.shutter 仍未映射（不再污染 _pending_shutter）。
- 全部仍是**宿主演示**：菜单树/层级未解，固件 UI 在稳态不被调度（60M 条 0 命中）。

---

## 3. 真实点击实测（--camera 窗口）

- CUA 截图确认新按键条两行：第一行 AF / S1 半按 / S2 全按 / DISP / MENU / KEY91；第二行 4WU 上 / 4WD 下 / 4WL 左 / 4WR 右 / 4WOK（视觉确认标签正确）。截图只在 CUA 附件里，未入库。
- 基线：`_analysis/frame_ui.png` 384×288，白行分数 [0, 0.39, 0, 0, 0, 0] → 选中第 1 项 Date Format。
- **20:37:58 成功**：真鼠标（Win32 SetCursorPos + mouse_event；同一 Python 进程内 minimize/restore 后 SetForegroundWindow，点前校验 WindowFromPoint==TkChild 且 fg==Tk）点 **4WD**（屏幕 207,1027）→ frame mtime 20:37:58，白行分数 [0, 0, 0.38, 0, 0, 0] → 选中第 2 项 **World Time**。**4WD 下移被实点证实**。
- 之后不可作数/未完成（原因实录）：
  - 桌面同时被用户使用（Chrome 多次切前台；CUA `activate` 返回 FOREGROUND_DENIED；SetForegroundWindow/AttachThreadInput 返回 0；SetWindowPos(HWND_TOPMOST) 返回 1 但 exstyle 不变；PostMessage 注入 WM_LBUTTONDOWN/UP 不触发 Tk 绑定）。且 minimize/restore 后窗口被系统换位/改宽：主窗 rect 从 (-60,400)-(795,1077) 变 (237,391)-(997,1068)，宽 855→760（Tk 状态/标注文字长度会改请求宽度）。
  - 固定坐标后续点击因此失准：20:38:18 点「4WR 屏幕坐标 (417,1027)」实际使选中从行 2 跳到行 3（Composite Mode）→ 落在错按钮上，**不能算 4WR 的观测**。
  - 改为「每次动态取 key_canvas 子窗矩形再算按钮中心」后，20:39:13 一次 4WU 点击（点前 hit=TkChild、fg=Tk）在 1.9s 内 frame 未变且前台已变回 Chrome 0x30580（用户切窗）→ 未确认送达，不作结论。
- 20:39:43 用户「收尾/暂停」→ 杀 --camera 后台 job（pwsh-192941e56fc74acd killed）、python 进程 0、窗口关闭。
- **结论**：m46 菜单键逻辑由单测（含真固件采样）覆盖；UI 实点只实证 4WD 一键。其余 10 键实点回归待桌面空闲重做：动态取 TkChild key_canvas 矩形 + 点前校验 fg==Tk 与 WindowFromPoint==TkChild，每步等 1.9s 并记 frame mtime/白行。

---

## 4. 验证（本机实测）

- 聚焦 pytest（shim 环境）：test_ui_matrix_keys + test_ui_fwmenu + test_ui_keylabels + test_ui_input + test_keypad + test_ui_screen + test_ui_realscreen → **127 passed**（5.93s）。
- `pytest --collect-only`：**510 tests collected**。
- `run_ui.py --selfcheck`：4 源全 OK，exit 0。
- `check_all.py --fast`：**四项全通过，33.4s**（20:4x；pytest 全量 SKIP）。
- `consistency_check.py`：改文档（**500→510 项**）后复跑全一致（见提交输出）。
- **全量 510 的 check_all（不 --fast）未重跑**：改动后用户叫停收尾；m46 改的是 UI/输入桥，严格基线与 LV 回归在 --fast 已绿（verify_all 21.3s / verify_lv 11.4s）；pytest 全量 510 待下一棒（记得 shim + 工作区 TEMP；pytest 全量 500 的干净结果见 §1）。

---

## 5. 诚实边界

1. `--camera` 菜单仍是**宿主演示**（固件字库像素、固件原文文案；排版/层级/选中/触发是宿主）；四向键/MENU 的动作依据手册 p.11，但「4WU=列表上、4WD=列表下、MENU=返回上一级」接在宿主演示菜单上属映射推断，未实机验证。
2. 同 m44/m45：DISP↔INFO 未证实；0x91/0x21 未定名（`m47_key_unknown_probe.md`：仍无新名字，新增的是否证与调用图）。
3. 实点仅 4WD 一键被 UI 级证实（§3）；其余为单测/真固件采样单测。不把 4WR 的错位点击当 4WR 行为证据。
4. 全量 500 干净结果是在「沙箱垫片 + 工作区 TEMP」下取得；直接裸跑本会话环境会因 tmp_path 报 24 errors（环境原因，不是代码）。
5. 510 全量未重跑（§4）。
6. 收尾时并行的两份只读调查（m47_*）只是资料/证据，尚未落地到源码：路线 A 的 PANEL_ITEMS 修正、页码双标、第三屏选择屏（见 `m47_routea_manual_next.md` §3–§4，待做）。

---

## 6. 复现

```powershell
$PY = 'C:\Users\16454\AppData\Local\Programs\Python\Python313\python.exe'
Set-Location F:\gfx100s-emulator\pentax
# 本会话（workspace-write 沙箱）跑 pytest 全量：加垫片 + 工作区内 TEMP
$env:PYTHONPATH = 'F:\gfx100s-emulator\pentax\_analysis\refs\sandbox_site'
$env:TEMP = 'F:\gfx100s-emulator\pentax\_analysis\refs\pytest_tmp_gate'; $env:TMP = $env:TEMP
& $PY -u _analysis\check_all.py                # 四项全量；现在会打印 pytest 摘要行
# 聚焦
& $PY -m pytest tests/test_ui_matrix_keys.py tests/test_ui_fwmenu.py tests/test_ui_keylabels.py tests/test_ui_input.py -q -o addopts=
# 真窗口（需桌面空闲；法：真鼠标）
& $PY run_ui.py --camera
```
