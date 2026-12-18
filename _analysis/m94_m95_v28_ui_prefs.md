# m94–m95 · v28.0 GFX 对标窗口显示：宿主窗口偏好（JSON 持久化 + 重启恢复）

> 日期：2026-12-19 凌晨场（04:33–04:4x，Asia/Shanghai）；goal `goal-1618a6f4-6c72-4dc7-bd33-dab45bc43398`；基线 v27.0 `5d9cbcc`/`c563f8b`（596 tests）。
> 仍为宿主 UI 窗口管理功能：只持久化**宿主 UI 状态**（ui_theme、body_theme、三面板 open、float Pin/scale），不存固件/镜像/检查点/宿主参数/屏幕像素；不改引擎。

## 0. 一句话

新增可选 `--prefs-file PATH`：提供时启动读取**宿主窗口偏好 JSON**（默认不落盘），恢复 UI 配色、body 主题、三面板开合、float Pin 与 1×/2× 缩放；运行中在开/关面板、主题切换、float Pin/缩放、body 主题切换、主窗关闭等变化时**原子保存**，重启后恢复。`ui_prefs.py` 纯逻辑做严格校验/默认回退/warnings/原子写（临时文件 + `os.replace`）；损坏 JSON/未知主题/非法类型/不支持版本安全回退默认并状态栏警告，不崩溃、不覆盖坏文件直到下一次状态变化。无 `--prefs-file` 时完全不读写文件（v27 及以前行为不变）。测试 596→**603**（+7）；隐藏 Tk smoke（保存→重启恢复 daylight+studio+三面板+Pin+2×/960×640）与真窗 `--prefs-file` 恢复四窗 CUA 证据。

## 1. 实现

### 1.1 `k3ii/ui/ui_prefs.py`（新；纯逻辑，无 Tk）
- 常量：`PREFS_VERSION=1`；`BODY_THEMES=("dark","studio")`（与 `body.theme_names()` 守卫相等）；`PANEL_IDS=("float","body","controls")`（与 `WINDOW_ORDER` 相等）。
- `default_prefs()`：`{version:1, ui_theme:"origin", body_theme:"dark", panels:{float:{open:false,pinned:false,scale:1}, body:{open:false}, controls:{open:false}}}`（每次新对象）。
- `sanitize_prefs(raw, body_themes=BODY_THEMES)` → `(clean, warnings)`：
  * 非 dict 顶层 → 默认 + warning；`version` 存在且非 int 1（bool/str/None/其它）→ 默认 + warning；缺失 version 按当前接受；
  * `ui_theme` 经 `normalize_ui_theme`；未知→origin + warning；`body_theme` 必须在白名单，否则 dark + warning；
  * `panels` 非对象→默认 + warning；逐面板对象；`open`/`pinned` 严格 bool（int 1 不接受）；`float.scale` 严格 int ∈{1,2}（2.0/True/3 非法回退1+warning）；未知面板/未知顶层键忽略；缺失填默认；
  * 纯函数不抛、不改输入。
- `prefs_to_layout_kwargs(prefs)`：`{opened:{id:True...}, pinned:{...}, scales:{"float":2?}}` 供 `WindowLayout(**…)`。
- `load_prefs(path, body_themes)` → `(prefs, warnings, loaded)`：空/缺失→默认,[],False；坏 JSON/读失败→默认,["读取偏好失败：…"],False；可解析→sanitize，loaded True（未知主题/版本等返回默认+warning）。
- `save_prefs(path, prefs, body_themes)` → `(ok, warnings)`：先 sanitize；`path.parent.mkdir(parents=True, exist_ok=True)`；写 `<name>.tmp`（UTF-8、`ensure_ascii=False`、`indent=2`、`sort_keys=True`）再 `os.replace` 原子替换；失败捕获、清 tmp、返回 False+warnings；空路径返回 (False,[…])。

### 1.2 TkApp 接线（`app.py`）
- `TkApp(..., ui_theme=..., ui_prefs_path=None)`：`__init__` 最前若 path 非空→`load_prefs`；`ui_prefs_warnings` 记录；loaded 时 **prefs 的 ui_theme/body_theme 覆盖传入的 `--ui-theme`/`--theme`**（文档/help 明示优先级）；随后现有 `normalize_ui_theme`/`body_theme` 使用覆盖后的值。
- 构造 `WindowLayout(**prefs_to_layout_kwargs(_prefs_loaded))`（open/Pin/scale）；`_build` + 初始 `apply_ui_theme_tree` 后：对每个 `open_ids` 调 `open_panel(key, arrange=False)`（`_restoring_prefs=True` 抑制保存/状态写入），恢复后置 False 并 `root.after(350, arrange_panels)`；有 warnings 时状态栏提示『宿主窗口偏好有警告（已回退/忽略部分字段）：…』。
- `ui_prefs_snapshot()`：当前 `ui_theme`/`body_theme`/WindowLayout→规范 dict；`_save_ui_prefs()`：无 path 或恢复中→False；`save_prefs`；warnings 存 `ui_prefs_warnings`；不抛异常。
- 保存触发：`open_panel`/`close_panel` changed 后；`cycle_ui_theme` 更新后；`TkApp.close()` 开头（主窗关闭前）；`_restoring_prefs` 期间不写。
- `body_theme` 同步：BodyPanel `_on_theme` 同时写 `app.body_theme=self.theme` 并 `_save_ui_prefs()` → 偏好反映机身窗当前主题；FloatPanel `_on_pin`/`_on_scale` 在状态更新后调 `app._save_ui_prefs()`。

### 1.3 CLI / 帮助（`run_ui.py`）
- 新 `--prefs-file PATH`（default None；metavar PATH）：help 说明读取/保存/只存宿主 UI 状态/文件内 ui_theme/body_theme 优先于 `--ui-theme`/`--theme`/损坏安全回退/默认不落盘；docstring 示例行；TkApp 传 `ui_prefs_path=getattr(args,"prefs_file",None)`。
- 无 `--prefs-file` 时 `ui_prefs_path=None`：不读不写任何偏好文件；既有 CLI/隐藏 smoke/测试不受影响。

## 2. 证据

### 2.1 隐藏 Tk smoke `_analysis/refs/v28_prefs_smoke.py`（真实 TkApp，隐藏 root；stub session/bridge，真实 RealStatusSource）
- 初始（path 尚未写）：origin/dark/无面板/文件不存在/warnings []。open_panel float/body/controls → 文件生成，三面板 open True（只包含宿主 UI 字段）。
- `pin_btn.invoke()` → pinned True 已保存；`scale_btn.invoke()` → scale 2 已保存；`cycle_ui_theme(1)` → daylight 已保存；`body.theme_btn.invoke()` → studio，app.body_theme=studio，文件 body_theme studio。
- 送帧：float canvas 960×640（2×）、按钮文本『置顶 Pin：开…』『缩放：2×…』；保存 JSON：`{"body_theme":"studio","panels":{"body":{"open":true},"controls":{"open":true},"float":{"open":true,"pinned":true,"scale":2}},"ui_theme":"daylight","version":1}`。
- 重启第二个 TkApp（同 prefs path）：`5 restored state: daylight studio ('float','body','controls') pinned/scale True 2 panels keys ['body','controls','float'] warnings []`；三面板对象已创建且 float visible、body.theme=studio、controls 按钮『界面配色：daylight（点此切换）』；root bg #f2ede2、controls summary #bf4e12；float pin/scale 文本对、topmost=1；送帧后 float canvas **960×640**、body canvas bg(studio) `#f1efe9`、caption 主题 studio。
- 坏 JSON prefs：第三个 TkApp → origin/dark/无面板/warnings 含『读取偏好失败…』、状态栏警告文本；不崩溃。

### 2.2 真实窗口 CUA（`--prefs-file` 只用偏好启动，不传任何面板/主题 flag）
- 预置 `_analysis/refs/v28_prefs_demo.json`：ui_theme daylight、body_theme studio、float/body/controls open true、float pinned false/scale 1。
- 启动：`python run_ui.py --realscreen --prefs-file _analysis/refs/v28_prefs_demo.json` → CUA 实测四窗自动恢复：main (215,193,1036,1240)（daylight）；float (1265,10,515,440)；body (1265,458,662,312)（studio 主题；caption 比 dark 宽 4px → 窗宽 662）；controls (1265,778,450,658)（按钮 daylight）；main right1251→x1265 gap14；bottom1436≤1440；无重叠。
- 截图：`docs/images/k3ii-v28-prefs-restored-main-daylight.png`（1036×1240；`BD2FF4E26DE2BE9AA472981094FC651BCC5389241FB02B4AED9A78679C124027`）；`k3ii-v28-prefs-restored-body-studio.png`（662×312；`1C461C8209CAAC5CE6F4CFA1DC410A3DEC50FC54357CB257B86DFBC96FC8BB52`）；`k3ii-v28-prefs-restored-controls.png`（450×658；`B3359FFFDF8757BA4BB61F5795F76AF4CD837A66E9298064DAB7EF7197629677`）。
- 注：主窗/控制窗截图与 v26 daylight 截图像素相同（内容一致，同 hash 属正常）；body 为 studio 主题新截图。

## 3. 测试（新增）

| 文件 | 数量 | 内容 |
|---|---|---|
| `tests/test_ui_ui_prefs.py`（新） | 4 | 默认/catalog 一致；sanitize 合法/部分/未知/版本/类型错/scale 严格；prefs_to_layout_kwargs 与 WindowLayout 兼容；save/load roundtrip、覆盖写、无 tmp 残留、空路径、缺失、坏 JSON、未知主题、写失败不抛、保存前清洗警告。 |
| `tests/test_ui_ui_prefs_app.py`（新） | 3 | `ui_prefs_snapshot` 默认/变更；`_save_ui_prefs` 无 path 不写/有 path roundtrip/_restoring_prefs 抑制/写失败 False/非法 snapshot 清洗+警告；run_ui `--prefs-file` 静态文案/透传/既有 `--ui-theme` 保留。 |
| 既有测试 | 全通过 | 596 + 7 = **603**；`test_ui_panels`/`test_ui_controls_panel`/`test_ui_ui_theme_app` 等 fake app 因 `getattr`/`_save_ui_prefs` 安全 no-op 不受影响；`test_exit_hardening` close 既有守卫通过。 |

- collect **603**；源 def **589**；focused **113 passed**（realscreen31 + panel_hostsync3 + hostparams10 + hostdials10 + window_layout9 + panels11 + keybindings5 + controls_widgets4 + controls_panel2 + matrix_keys10 + keylabels5 + ui_theme3 + ui_theme_app3 + ui_prefs4 + ui_prefs_app3 = 113）；无字体 **108 passed, 5 skipped**。

## 4. 诚实边界 / 未做

- **仅宿主 UI 偏好**：ui_theme/body_theme/三面板 open/float Pin/scale；**不保存**固件/镜像/检查点/宿主参数（快门/ISO/模式等）、屏幕状态/页面、手动窗口坐标、body 窗面选择等；重启后屏幕回到默认 Status、宿主参数回默认（除非以后另做）。
- 偏好文件内容的 `ui_theme`/`body_theme` **优先于** CLI `--ui-theme`/`--theme`（help 已说明）；无 `--prefs-file` 完全不读写文件；不自动创建默认 prefs 文件。
- 写入触发为状态变化与主窗 `close()`；若进程被强杀/崩溃且此前有未触发保存的变动（例如仅有手动拖动系统标题栏改位置，本就不持久化），不会落盘；启动恢复期间不重复写文件。隐藏 smoke 用状态动作保存验证；完整 close 路径被既有 close 守卫单测覆盖，但 smoke 未实际运行 stub close（会 hard-exit）。
- 恢复的面板先显示（float 2× 在无帧时仍是 480×320 画布，收到/抓帧后 `_render` 更新为 960×640；隐藏 smoke 送帧后验证 960×640；真实 auto capture 自动送帧）；启动后的重排依赖 root Configure/after(350)。
- 只做宿主 JSON 偏好（本地文件，用户显式提供路径）；无加密/权限位特殊处理；默认不创建；坏文件保留不被覆盖直到下一次状态变化；多实例同时写同一文件无跨进程锁（最后写者胜）。
- 未改引擎/镜像/检查点；无图像后处理/光学/音频/六面/语言；未跑 soak。

## 5. 文件/验证

- 代码：`k3ii/ui/ui_prefs.py`（新）、`k3ii/ui/app.py`、`k3ii/ui/panels.py`、`run_ui.py`；测试：`tests/test_ui_ui_prefs.py`（新）、`tests/test_ui_ui_prefs_app.py`（新）。
- 证据：`docs/images/k3ii-v28-prefs-restored-*.png`（3 张）；`_analysis/refs/v28_prefs_smoke.py`、`v28_prefs_demo.json`（ignored）。
## 6. 全量验证（提交前）

- **603 passed, 0 skipped, 1 warning in 410.33 s**（pytest 411.2 / verify_all 22.6 / verify_lv 12.3 / consistency 1.0）；四项 **447.0 s**；AV 148；wrapper **exit 0**（04:37:17–04:44:44）→ `_analysis/m94_gate_full_603.txt`。
- collect 603 / 源 def 589；focused **113 passed**；无字体 **108 passed, 5 skipped**；doc audit 162/162/0；consistency 一致。
- verify_evening/selfcheck/demo/clean-clone 见 `PENTAX-K3II-收口-v28.0-2026-12-19.md` 与推进记录。
