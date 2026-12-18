# m96 · v29.0 GFX 对标窗口显示：机身窗单面视图（全部/正/背/顶 + F11 + prefs body_face）

> 日期：2026-12-19 凌晨场（04:49–04:5x，Asia/Shanghai）；goal `goal-1618a6f4-6c72-4dc7-bd33-dab45bc43398`；基线 v28.0 `edc6b50`/`ab41909`（603 tests）。
> 仍为宿主窗口显示功能：只对已有三面矢量机体（正/背/顶）做单面查看；不是 GFX 六面，不是贴图，不放大/不生成细节，不碰固件/镜像/检查点/引擎。

## 0. 一句话

机身窗新增**面视图**：`全部（正/背/顶）`→`正面`→`背面`→`顶面`→循环。机身窗工具条 `面：…（点此切换）` 或 **F11** 切换（`_cycle_body_face` / `BodyPanel.cycle_face`）；单面时只画该面的 body 图元（前面 14 / 背面 17 / 顶面 18 个 vs 全部 49），背屏/EVF 镜像只在背面/全部，肩屏只在顶面/全部；单面画布收窄为 360×210（正/背）或 420×210（顶）但**保持 210 高**（窗口高仍 312，不破坏三面板右列），caption 改单面说明，工具条映射提示在单面时隐藏（避免撑宽）；`body_face` 进入宿主偏好 JSON（`--prefs-file`/默认 all；`--body-face` CLI）。测试 603→**607**（+4：body_view 3 + prefs_app 1）。

## 1. 实现

### 1.1 `k3ii/ui/body_view.py`（新，纯逻辑）
- `BODY_FACE_ORDER=("all","front","back","top")`；`BODY_FACE_LABELS`（全部（正/背/顶）/正面/背面/顶面）；`BODY_FACE_BUTTON_TEXT`（`面：全部（点此切换）`、`面：正面（点此切换）`、…）；`normalize_body_face(value)`（非法 `ValueError`）；`next_body_face(current, step=1)` 环绕；`face_button_text(face)`；`face_caption(theme, face)`（all 与 v24 `body_window_caption` 完全一致；单面分别注明 `正面无屏/肩屏镜像`、`背屏/EVF 为主窗镜像`、`肩屏为主窗镜像`）。
- `BODY_FACE_CANVAS = {"all":(640,210), "front":(360,210), "back":(360,210), "top":(420,210)}`：**同高 210**，只收窄，避免改变机身窗高度。

### 1.2 `BodyPanel`（`panels.py`）
- `__init__`：`self.face = normalize_body_face(getattr(app,"body_face","all"))`（异常回 all）；`self.face_btn=None`、`self.hint_label=None`。
- `_build`：画布尺寸按 `BODY_FACE_CANVAS[self.face]`；工具条加 `face_btn`（主题/面/抓一帧）；捕获 mapping 提示 label 存为 `self.hint_label`；caption `wraplength=620`。
- `_draw`：`all` → 原 `compose_parts((0,0,640,210), theme)`；单面 → `body_parts(face, theme)` 后 `scale_parts(..., (6,6,w-12,h-12), keep_aspect=True)`（6px padding、等比居中；正面 bbox≈(89,38)-(271,180)、背面≈(90,38)-(270,180)、顶面≈(117,46)-(303,164)）；画布 `configure(width,height)`、canvas bg 仍取 body 主题；重画后若有 `_last_capture` 调 `update_frame(*last)`（重建该面所需的 LCD/EVF mirror Image 对象；无屏面自然为空）；caption=`face_caption(theme,face)`；`face_btn` 文本 `face_button_text`；`hint_label` 只在 all 时 pack（单面 `pack_forget` 以让窗口变窄）；主题按钮同旧。
- 新方法 `set_face(face, announce=True, save=True)`：设 `self.face` 与 `app.body_face`、调画布宽度/`_draw`、`top.update_idletasks`、`app.arrange_panels()`；状态栏 `机身窗：显示面 → <label>（宿主三面矢量；非六面/非贴图）`；`app._save_ui_prefs()`；返回 face。`cycle_face(step=1)`、`_on_face()` 委托。
- 单面时点击仍走同一 `hit_parts(self._parts,x,y)`（命中仅该面 parts）；`front.release` 仍→S1/pending shutter；`back.af`→AF、`back.menu`→KEY90 等只在该面可见时可点。`_flash_pressed`/`pressed_parts` 对单面 parts 有效。

### 1.3 快捷键 / CLI / prefs
- `keybindings.DEFAULT_ROWS` 11→**12**：`cycle_body_face` F11 标签机身面；`compact_hint` 加 `F11 机身面`（重排为 F5..F11 · [ ] · , . · Ctrl+R；控制在 450×658 仍 2 行快捷键 + 1 行提示？实测控制窗仍 450×658）；`REALSCREEN_KEY_LEGEND` 追加 `· F11 机身面`。
- `TkApp(..., body_face="all")`；prefs 加载时 `body_face = _pf.get("body_face","all")`；`self.body_face` normalize；`ui_prefs_snapshot` 增 `body_face`；`_run_shortcut`: `cycle_body_face`→`_cycle_body_face(1)`。
- `_cycle_body_face(step=1)`：若 `_panels['body']` 存在且可 `cycle_face` → 交给面板（重画/重排/保存）；否则更新 `app.body_face` + `_save_ui_prefs()` + 状态栏 `机身窗未开：显示面 → …（F7 开机身窗后生效；宿主三面矢量）`；非法旧值兜底从 all 开始。
- `ui_prefs.py`：`default_prefs` 增 `"body_face": "all"`；`sanitize_prefs` 增 body_face 白名单（四值；非法回退 all+warning）；`prefs_to_layout_kwargs` 不变；docstring 更新。v28 prefs 无 body_face → 默认 all（兼容）。
- `run_ui.py`：新 `--body-face {all,front,back,top}`（default all；help；docstring 示例 `--body-face back`）；TkApp 传 `body_face=getattr(args,"body_face","all")`；`--prefs-file` 里的 body_face 优先（同 ui_theme/body_theme 说明）；prefs help 文案提 body_face。

## 2. 证据

### 2.1 隐藏 Tk smoke `_analysis/refs/v29_face_smoke.py`（实际 TkApp + RealStatusSource；不显示）
- 初始 all：face all，canvas 640×210，49 parts，faces [back,front,top]，lcd1 evf1 shoulder2；caption 三面原文；btn 面：全部。
- `face_btn.invoke()` 循环：front → canvas 360×210、14 parts（front only）、lcd0 evf0 shoulder0、caption 单面正面；back → 360×210、17 parts、lcd1 evf1 shoulder0；top → 420×210、18 parts、shoulder2；all → 640×210、49 parts、lcd/evf/shoulder 回来。
- F11：`_on_keypress(F11)` 后 front；点击 `front.release` 中心 (227,123.5)→S1、pressed['S1']、pending_shutter True；F11 再三次 back→top→all。
- 关掉并 pop 掉 body 面板后 F11：`app.body_face` 存 front，状态栏『机身窗未开：显示面 → 正面（F7 开机身窗后生效；宿主三面矢量）』；重开 panel.face=front、canvas 360×210、14 parts。
- `set_face('back')` 后 prefs 文件 body_face=back；重建 TkApp（同 prefs path）→ restored body_face=back、panel face back、canvas 360×210、caption 背面；送帧后 lcd1 evf1 shoulder0。

### 2.2 真实窗口 CUA 截图（prefs 只开 body；其余面板关）
| 面/主题 | main bounds | body bounds | 截图（sha256） |
|---|---|---|---|
| all（v28 prefs 无 body_face → all；daylight+studio） | 241,193,1036,1240 | 1291,458,799,312 | `docs/images/k3ii-v29-body-all-four-windows.png`（799×312；`86F9C4B3EBE4E275954FF82D8B6CF3944BBEF2B4F4C88BCD9E35C7B26CD4859E`） |
| 正面（origin+dark） | 163,156,1036,1240 | 1213,187,515,312 | `k3ii-v29-body-front-face.png`（515×312；`89D1FD15B19D4CA0F9C35DA037DCC881AE19998B33B8D6292931E05CA53F7940`） |
| 背面（daylight+studio） | 345,193,1036,1240 | 1395,224,536,312 | `k3ii-v29-body-back-face.png`（536×312；`3E9A8A18609029AD7EA09B4EAA8ECEBCC50EB1A2A65967BE96FE39013D959700`） |
| 顶面（midnight+dark） | 319,193,1036,1240 | 1369,224,499,312 | `k3ii-v29-body-top-face.png`（499×312；`B769865EB278F31CCE933BD097F9FE5BD0A42BE0EE65D4BBB29EE785AC9BAD3F`） |

- all 四窗（v28 prefs + v29，四窗都开）：main (241,193,1036,1240)、float (1291,10,515,440)、body (1291,458,799,312)、controls (1291,778,452,658) → 无重叠、bottom1436；body 工具条多面按钮后 all 宽 799（v28 662+面按钮/提示；仍 ≤ 1307 右列宽度，2560 屏 fit）。
- 单面窗高均 312（与 all 同）→ 三面板右列总高不变；widht 由 caption 自然宽度决定 499–536（< all 799）。单面截图里工具栏只剩 主题/面/抓一帧（映射提示隐藏，避免撑宽）。

## 3. 测试（新增/更新）

| 文件 | 数量 | 内容 |
|---|---|---|
| `tests/test_ui_body_view.py`（新） | 3 | 面目录/标签/按钮/画布尺寸/环绕/非法 ValueError；face_caption all==body_window_caption 且单面文案互异、主题替换；画布同高/变窄 sanity。 |
| `tests/test_ui_ui_prefs.py`（更新） | 4 | 默认/`_custom` 加 body_face；四合法值/非法回退 all+warning；其余 roundtrip 不变。 |
| `tests/test_ui_ui_prefs_app.py`（更新） | 4（+1） | `_fresh_app` body_face=all；snapshot/save 包含 body_face；新 `test_cycle_body_face_without_tk_and_panel`（无机身窗→app.body_face 环绕+状态提示+异常兜底；有面板→委托 panel.cycle_face）。 |
| `tests/test_ui_keybindings.py`（更新） | 5 | 12 行/chord；F11→cycle_body_face；hint/compact 含 F11 机身面；TkApp F11 分发（stub `_cycle_body_face`）。 |
| 既有 UI/全部 | 603→**607** | collect 607，源 def 593；focused **117 passed**；无字体 **112 passed, 5 skipped**。 |

## 4. 诚实边界

- 单面只是从已有三面矢量（正/背/顶）中隔离查看：**不是 GFX 六面**、不是独立每面窗口、不是贴图；无放大（面仍约 198px 高，与 all 中相近，甚至略小），无额外细节/插值。
- 单面时 tooltip/映射提示隐藏（为窄窗）；映射规则不变（back.menu→MENU、back.af→AF、front.release→S1；其它不映射）；只有对应面可见的部件可点。背屏/EVF 仅背面/全部，肩屏仅顶面/全部；正面无镜像（caption 明示）。
- 单面窗口高仍 312；宽度由 caption 自然宽度 499–536；all 宽 799（新增面按钮/旧提示）——右列仍 fit 2560；更小屏只靠现有 arrange 兜底，`--body-face` 与三面板全开的极端小屏未穷举。
- `body_face` 偏好写入 JSON；旧 v28 prefs 无该字段 → all；`--body-face` 与 prefs 同时给出时 prefs 优先；F11 只改变机身窗/存储面，不改 affinity/其它；无图像后处理/光学/音频/六面/语言；未改引擎/镜像/检查点；未跑 soak。

## 5. 文件/验证

- 代码：`k3ii/ui/body_view.py`（新）、`k3ii/ui/panels.py`、`k3ii/ui/app.py`、`k3ii/ui/keybindings.py`、`k3ii/ui/ui_prefs.py`、`k3ii/ui/realscreen.py`、`run_ui.py`；测试：`tests/test_ui_body_view.py`（新）、`tests/test_ui_keybindings.py`、`tests/test_ui_ui_prefs.py`、`tests/test_ui_ui_prefs_app.py`。
- 图片：`docs/images/k3ii-v29-body-*.png`（4 张）；脚本 `_analysis/refs/make_v29_prefs.py`、`v29_face_smoke.py`（ignored）。
## 6. 全量验证（提交前）

- **607 passed, 0 skipped, 1 warning in 404.25 s**（pytest 405.1 / verify_all 21.7 / verify_lv 12.3 / consistency 1.1）；四项 **440.1 s**；AV 148；wrapper **exit 0**（04:55:17–05:02:37）→ `_analysis/m96_gate_full_607.txt`。
- collect 607 / 源 def 593；focused **117 passed**；无字体 **112 passed, 5 skipped**；doc audit 162/162/0；consistency 一致。
- verify_evening/selfcheck/demo/clean-clone 见 `PENTAX-K3II-收口-v29.0-2026-12-19.md` 与推进记录。
