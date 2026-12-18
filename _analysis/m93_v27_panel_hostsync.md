# m93 · v27.0 GFX 对标窗口显示：Control Panel 宿主联动（A/LV/C 的 changed 值格 + caption/info 证据）

> 日期：2026-12-19 凌晨场（04:18–04:2x，Asia/Shanghai）；goal `goal-1618a6f4-6c72-4dc7-bd33-dab45bc43398`；基线 v26.0 `1cff3b7`/`f6c3314`（593 tests）。
> 仍为**宿主演示/宿主绘制**：只让 Control Panel 的对应**文本格**在 host 参数 changed 时显示该值（与 v22 Status/Live View 的 changed-override 规则一致）；不改固件/镜像/检查点/引擎；不做图像后处理；默认（未改）逐字节/原 hash 不变。

## 0. 一句话

此前 Control Panel A/LV/C 的 28 项字段是手册示例**静态**；v27 让 4 个 host 参数在 changed 时覆盖对应格：**focus→A #16 AF Mode**、**format→A/LV #19 File Format**、**filter→A/LV/C #9 HDR Capture**、**exposure_mode→C #23 模式字母 + #2 模式全名**（P=Program AE / Sv=Sensitivity Priority / Tv=Shutter Priority / Av=Aperture Priority / TAv=Shutter & Aperture Priority / M=Manual Exposure / B=Bulb / X=Flash X-Sync）。未改动的格仍为手册示例；面板 caption 在出现宿主改值格时追加『宿主改值格：…（仅 changed 项覆盖手册示例）』；`info` 增 `panel_host_overrides`/`panel_host_fields`。测试 593→**596**（+3 `test_ui_panel_hostsync.py`）；4 张动态面板 PNG 目视/哈希证据。

## 1. 实现

### 1.1 `hostparams.py`
- `PANEL_HOST_KEYS = ("exposure_mode", "focus", "filter", "format")`。
- `HostParams.panel_overrides()`：只返回 `PANEL_HOST_KEYS` 中 `is_changed` 的键→当前值（插入序同常量）；未改 `{}`。与 Status/LV 的 override 同原则：未改→各屏手册示例保持原样。

### 1.2 `realscreen.py` 渲染
- 新纯常量/函数：`PANEL_HOST_FIELD_BY_VARIANT = {"A": {"focus":16,"format":19,"filter":9}, "LV": {"format":19,"filter":9}, "C": {"exposure_mode":23,"filter":9}}`；`PANEL_HOST_FIELD_LABELS`；`PANEL_C_MODE_PROGRAM`（8 模式全名）；`panel_host_fields(variant, overrides)`（该变体实际覆盖键→字段号）；`panel_host_caption(variant, caption, overrides)`（无覆盖原样；有覆盖追加 ` · 宿主改值格：…（仅 changed 项覆盖手册示例）`）。
- `render_panel(width, height, variant="A", values=None)`：`values` 仅 changed 的 host 参数；默认 None/{} 走原手册示例。
  * #9 HDR Capture：`filter` 值去 `HDR ` 前缀（HDR 1/2/3→1/2/3；OFF→OFF）；A/LV/C 同一逻辑。
  * #16 AF Mode（仅 A 分支，非 LV）：`focus` 值（AF.S/AF.C/MF）原位置/字号 17。
  * #19 File Format（A/LV）：`format` 值（RAW/JPEG/RAW+）原位置/字号 17。
  * 调用顺序/次数不变（A 31 次 `_text`、LV 32、C 23 含新参数路径）；默认路径逐字节同旧 hash（`test_ui_hostparams` 既有 `e0759a4e…/dcf0486b…/acf18b8f…` 仍通过）。
- `render_panel_lv(width, height, values=None)` 透传；`render_panel_c(width, height, values=None)`：
  * #2 模式名：`PANEL_C_MODE_PROGRAM.get(mode,"Program AE")`，默认 P 仍 19pt，非 P 用 13pt 以适配框宽（TAv 长名 `Shutter & Aperture Priority` 等目视不溢出）；
  * #23 模式字母：`exposure_mode`（P..X；>2 字符如 TAv 用 17pt，其它 22pt）；默认 P 像素不变；
  * #9 HDR Capture：同 A/LV；其余格保持手册示例。

### 1.3 RealStatusSource 接线
- `_render('panel')`：取 `_panel_ov = self.host_params.panel_overrides()`；变体调用 `render_panel(_lv/_c)(values=_panel_ov)`（空则无参原调用）；设 `self.caption = panel_host_caption(variant, PANEL_CAPTIONS[variant], _panel_ov)`，因此 app `_on_capture` 读到最新 caption 并更新窗口 caption_label。
- `info`（仅 panel）：`panel_host_overrides`（完整 changed dict）、`panel_host_fields`（该变体实际覆盖的 {key: field_id}）；原有 `host_param_overrides`/`panel_variant`/`fields_drawn` 等保留。
- 切 A/LV/C（4WL/4WR）、离开 panel/回 panel、reset：key 处理器的 caption 复位 + 下次 capture 的 `_render` 重算覆盖说明；无残留。

### 1.4 App/Controls 接线
- 现有 `TkApp._set_param_value`/`_step_param`/`_turn_dial`/`_reset_host_params` 改动后自动 `capture(clean=False)`（realscreen cheap）→ `_render('panel')` 重新生 PNG → `_on_capture` 更新屏幕图 + caption_label + 三面板镜像；无需新增 app 逻辑。
- 控制窗的模式拨盘/对焦按钮（v25）现在也实时映射到 Control Panel C/A 的示意值；拨轮 `filter/format/focus/exposure_mode` 目标同样联动。

## 2. 证据

### 2.1 动态 Panel PNG（`_analysis/refs/wip_v27/v27_panel_demo.py` → `docs/images/`；480×320 宿主渲染）
| 文件 | 覆盖值 | sha256 |
|---|---|---|
| `k3ii-v27-panel-a-host-overrides.png` | A：focus AF.C / format RAW+ / filter HDR 1 | `639433E3E50BB0AE888FFA20811DA27781FE27833162F7FA8AEC614299FA0919` |
| `k3ii-v27-panel-lv-host-overrides.png` | LV：format RAW+ / filter HDR 2 | `EB9FEAEA805C829D999FAE90DAE636DC22155072752F6F37A6E09152E342B502` |
| `k3ii-v27-panel-c-host-overrides.png` | C：exposure_mode TAv / filter HDR 3 | `2F251C1E2A7DC885EFBA0F8A3750D86429065EE21800C2BCAD5F91673F09A83A` |
| `k3ii-v27-panel-c-mode-m.png` | C：exposure_mode M | `06CF975C7375B458DD06FA03F4F957AFB780E51D304C07F2EC2C015C4C035F61` |

- 目视：A #9 显示 `HDR/1`、#16 `AF.C`、#19 `RAW+`，无溢出；LV 相应对焦格保持人脸图标、#9 `HDR/2`、#19 `RAW+`；C #2 `Shutter & Aperture Priority`（13pt）完整、#23 `TAv`（17pt）在选中框内、#9 `HDR/3`；C M 显示 `Manual Exposure / M / HDR OFF`。

### 2.2 隐藏 Tk smoke `_analysis/refs/v27_panel_smoke.py`（实际 TkApp + RealStatusSource；不显示窗口）
- KEY8F → panel A：默认 caption == CAPTION_PANEL、无『宿主改值格』、PNG bytes==`render_panel()`。
- `_set_param_value('focus','AF.C')`（Tk 事件泵使 worker capture 完成）→ caption 含『AF Mode』，PNG bytes==`render_panel(values={'focus':'AF.C'})`。
- 再 format RAW+ / filter HDR 1 → A caption 含 AF Mode/File Format/HDR Capture，bytes==`render_panel(values=...)`。
- 4WR→LV：caption 含 File Format/HDR Capture 不含 AF Mode，bytes==`render_panel_lv(values=...)`。
- 4WR→C：此时仅有 filter=HDR 1（focus/format 不入 C 映射）→ caption 仅 HDR Capture，bytes==`render_panel_c(values={'filter':'HDR 1'})`；`_set_param_value('exposure_mode','Tv')` 后 caption 含 Exposure Setting/HDR Capture，bytes==`render_panel_c(values={'exposure_mode':'Tv','filter':'HDR 1'})`；状态栏为宿主参数说明。
- `_reset_host_params()` → C 无注记且 bytes==默认 `render_panel_c()`；4WL→LV 默认；4WL→A 默认。全部断言 True（smoke 日志）。

## 3. 测试（新增/更新）

| 文件 | 数量 | 内容 |
|---|---|---|
| `tests/test_ui_panel_hostsync.py`（新） | 3 | ① catalog/`panel_overrides` 仅 changed/映射/caption（无覆盖原样、A/LV/C 字段列表）；② `render_panel*` values None/{} 原字节；同示例值覆盖不变；各 override 值使像素变化且不同（A 4 种、LV 3 种、C 6 模式+ HDR）；③ RealStatusSource 全链路：默认 panel A info/caption/bytes → focus → +format → LV（focus 忽略）→ C（仅 filter）→ +exposure_mode Tv → reset 回默认 → LV/A 回默认；逐次比较 PNG bytes 与 render_* 同值） |
| 既有面板守卫 | 全通过 | `test_ui_hostparams` 默认 panel A/LV/C hash 不变；`test_ui_realscreen` 的 A/LV/C 文字/矩形/ink 金标/默认调用次数不变；`test_panel_variants_switch_reset_and_info`（默认 caption）通过。 |

- collect **596**（v26 593 +3）；源 def **582**；focused **106 passed**（31+10+10+9+11+5+4+2+10+5+3+3+3）；无字体 **101 passed, 5 skipped**。

## 4. 诚实边界

- 是 Control Panel 宿主绘制示范的**文本格变化**，不是固件 Control Panel、不是从固件读设置、也不是相机菜单状态；所有值来自宿主参数台（宿主演示）。
- **仅 changed 键覆盖**：未改格保持手册示例；因此 host 默认 `format=RAW`、`filter=HDR AUTO` 时面板仍是示例 `JPEG`/`OFF`（v22 已确立的 changed-override 口径）；当用户把 format 改回 RAW（=取消 changed）时面板回示例 JPEG，是这一口径的结果，不是从 host 值反推相机实际设置。文档/报告/caption 都应保留这一说明。
- 2 个格位对 host 值作展示映射：`filter` 的 `HDR 1/2/3` 去前缀显示为 `1/2/3`（HDR 标签已有）；C #2 模式全名为宿主静态表（P/Sv/Tv/Av/TAv/M/B/X）；非 P 模式名用 13pt，TAv 目视完整但字体较小；其余字段（像素/画质/驱动/闪光/测光/WB/自定义影像等）未映射到 Control Panel。
- 未做图像后处理（仅 PIL 文本/既有矢量图元）；未改引擎/镜像/检查点；Builder/固件屏幕不受影响。

## 5. 文件/验证

- 代码：`k3ii/ui/hostparams.py`（PANEL_HOST_KEYS/panel_overrides）、`k3ii/ui/realscreen.py`（render_panel/LV/C values、PANEL_C_MODE_PROGRAM、panel_host_fields/caption、_render/info/caption）；测试 `tests/test_ui_panel_hostsync.py`。
- 图片：`docs/images/k3ii-v27-*.png`（4 张）；脚本 `_analysis/refs/wip_v27/v27_panel_demo.py`、`_analysis/refs/v27_panel_smoke.py`（ignored）。
## 6. 全量验证（提交前）

- **596 passed, 0 skipped, 1 warning in 410.37 s**（pytest 411.2 / verify_all 22.7 / verify_lv 12.3 / consistency 1.1）；四项 **447.3 s**；AV 148；wrapper **exit 0**（04:22:08–04:29:35）→ `_analysis/m93_gate_full_596.txt`。
- collect 596 / 源 def 582；focused **106 passed**；无字体 **101 passed, 5 skipped**；doc audit 162/162/0；consistency 一致。
- verify_evening/selfcheck/demo/clean-clone 见 `PENTAX-K3II-收口-v27.0-2026-12-19.md` 与推进记录。
