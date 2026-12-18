# PENTAX K-3 II 固件模拟器 · 收口 v27.0（2026-12-19 凌晨场 · GFX 对标窗口显示：Control Panel 宿主联动）

> 触发：用户 2026-12-19 02:23 指令（对标 GFX 的窗口显示功能；不做图像后处理等复杂流程；持续到 11:30、不早停）。goal `goal-1618a6f4-6c72-4dc7-bd33-dab45bc43398`（rev3；objective=v23 收口 + v24+ 窗口显示至 11:30）。
> 计划 [自主长程计划 v24.0](PENTAX-K3II-自主长程计划-v24.0-2026-12-19.md)；记录 [自主推进 v24.0](PENTAX-K3II-自主推进-v24.0-2026-12-19.md)；入口 [v27.0](PENTAX-K3II-当前入口-v27.0-2026-12-19.md)；报告 `_analysis/m93_v27_panel_hostsync.md`；上一段 [收口 v26.0](PENTAX-K3II-收口-v26.0-2026-12-19.md)（`1cff3b7`；593 tests）。

## 0. 一句话

Control Panel 不再全静态：**changed 的宿主参数**按 A/LV/C 变体覆盖对应文本格（focus→A #16 AF Mode；format→A/LV #19 File Format；filter→A/LV/C #9 HDR Capture；exposure_mode→C #23 模式字母 + #2 模式全名）；无覆盖保持手册示例（默认渲染/原 hash 逐字节不变）；caption 在有宿主改值格时追加说明；`info` 增 `panel_host_overrides`/`panel_host_fields`。控制窗模式拨盘/对焦按钮/拨轮改动经现有自动 capture 实时反映到 Control Panel。测试 593→**596**（+3）；4 张动态 PNG 证据；全为宿主演示，不改固件/镜像/检查点/引擎，不做图像后处理。

## 1. 交付

### 1.1 `k3ii/ui/hostparams.py`
- `PANEL_HOST_KEYS = ("exposure_mode", "focus", "filter", "format")`；`HostParams.panel_overrides()` → 仅 changed 的键→当前值（顺序同常量；未改 `{}`）。
### 1.2 `k3ii/ui/realscreen.py`
- 常量/纯函数：`PANEL_HOST_FIELD_BY_VARIANT`（A `{focus:16,format:19,filter:9}`、LV `{format:19,filter:9}`、C `{exposure_mode:23,filter:9}`）；`PANEL_HOST_FIELD_LABELS`；`PANEL_C_MODE_PROGRAM`（8 模式全名）；`panel_host_fields(variant, overrides)`；`panel_host_caption(variant, caption, overrides)`。
- `render_panel(..., values=None)`：新增可选 values；#9 HDR（filter 去 `HDR ` 前缀）、#16 focus（仅 A）、#19 format（A/LV）在 changed 时替换文本；默认 None/{} 同旧调用序列/同像素。
- `render_panel_lv(..., values=None)` 透传；`render_panel_c(..., values=None)`：#2 模式名（默认 P→Program AE 19pt；非 P 13pt）、#23 模式字母（≤2 字符 22pt，其余 17pt）、#9 HDR；其余保持。
- RealStatusSource：`_render('panel')` 取 `_panel_ov=self.host_params.panel_overrides()`，有则 `render_*（values=_panel_ov）`，并设 `self.caption=panel_host_caption(variant, base, _panel_ov)`；info 增加 `panel_host_overrides`、`panel_host_fields`；key 处理器维持原 caption 复位（默认/切变体），`_render` 按覆盖重算。
### 1.3 现有 UI 联动
- 控制窗模式拨盘/对焦按钮（`_set_param_value`）、虚拟拨轮/参数台/重置（`_step_param/_turn_dial/_reset_host_params`）均已自动 capture；现在 Control Panel 的对应格/caption 随每次 capture 更新；重置后回默认 caption/像素。

## 2. 证据

- 4 张动态 PNG（480×320，`docs/images/`）：`k3ii-v27-panel-a-host-overrides.png`（AF.C/RAW+/HDR 1；`639433E3…0919`）、`k3ii-v27-panel-lv-host-overrides.png`（RAW+/HDR 2；`EB9FEAEA…B502`）、`k3ii-v27-panel-c-host-overrides.png`（TAv/Shutter & Aperture Priority/HDR 3；`2F251C1E…A83A`）、`k3ii-v27-panel-c-mode-m.png`（M/Manual Exposure；`06CF975C…5F61`）；全部目视文本不溢出。
- 隐藏 Tk smoke `_analysis/refs/v27_panel_smoke.py`：默认 A caption/bytes；set focus→AF Mode；+format/filter→三字段；LV 只 File Format/HDR；C 仅 filter 时只 HDR，set exposure Tv 后 Exposure Setting/HDR；bytes 与 `render_*（values）` 一致；reset 后 C/LV/A 均回默认 bytes/caption。全断言通过。

## 3. 验证

| 项 | 结果 | 证据 |
|---|---|---|
| collect / 源 def | **596** / **582**（v26 593/579 +3） | 本轮实测 |
| focused | **106 passed**（realscreen31 + panel_hostsync3 + hostparams10 + hostdials10 + window_layout9 + panels11 + keybindings5 + controls_widgets4 + controls_panel2 + matrix_keys10 + keylabels5 + ui_theme3 + ui_theme_app3） | 本轮实测 |
| 无字体 focused | **101 passed, 5 skipped** | 本轮实测 |
| 默认面板 hash | `e0759a4e…`（A）/ `dcf0486b…`（LV）/ `acf18b8f…`（C）保持；A 31/LV 32/C 23 次 `_text` 与矩形/ink 金标通过 | 既有 `test_ui_hostparams`/`test_ui_realscreen` |
| 隐藏 Tk smoke | `v27_panel_smoke.py` 通过 | `_analysis/refs/`（ignored） |
| 全量 gate（596） | **596 passed, 0 skipped, 1 warning in 410.37 s**（pytest 411.2 / verify_all 22.7 / verify_lv 12.3 / consistency 1.1）；四项 **447.3 s**；**AV 148**；wrapper **exit 0**（04:22:08–04:29:35 本机） | `_analysis/m93_gate_full_596.txt` |
| verify_evening | **exit 0 / 全部通过**（9 段 16 项 OK；最终 04:32:10 本机） | `_analysis/m93_verify_evening.txt` |
| selfcheck / demo | `--selfcheck` **exit 0、自检结果全部通过**（4 源 OK）；`run_demo.py --fast` **exit 0** | `_analysis/m93_selfcheck.txt`、`m93_demo_fast.txt` |
| 文档门禁 | doc audit 162/162/0；consistency 全部一致（最终复跑 06:1x） | 本轮实测 |
| clean-clone | HEAD `5d9cbcc`：**zip 8,291,249 B；初始 3956 = tracked 3954 + 2**（运行后 clone 内另有 138 个生成产物）；collect **596**（1.83 s）；selfcheck 全部通过（exit 0，3.5 s）；focused **106 passed**（exit 0，6.4 s）；`--fast` **40.0 s** 四项 OK（pytest SKIP，39.8 s）；demo `--fast` exit 0；副本 `F:\gfx100s-emulator\_audit_cleanclone_v27_final` | `_analysis/m93_clean_clone_v27_final.md` |

## 4. 诚实边界 / 未做

1. **宿主绘制/示意值**：Control Panel 是宿主近似复刻；changed 值仅覆盖对应文本格；非固件/机内状态、不写检查点/镜像/引擎、不读相机设置。
2. **changed-only 口径**：host 默认 `format=RAW`、`filter=HDR AUTO` 时面板仍示例 `JPEG`/`OFF`；改回默认（取消 changed）面板回示例；这是与 v22 Status/Live View 一致的演示口径，不表示相机实际值。
3. 仅映射 4 个 host 参数到 5 个字段位置（A #16/#19/#9、LV #19/#9、C #23/#2/#9）；其它 Control Panel 字段（ISO AUTO 范围、High-ISO NR、像素/画质/驱动/闪光、时间等）保持手册示例；C #16 仍人脸图标、#17 PEAK OFF 不随 focus 变。
4. `filter` 的 `HDR 1/2/3` 显示为 `1/2/3`（上方已有 HDR 标签）；C #2 非 P 模式名 13pt（TAv 长名目视完整但字体偏小）；不宣称像素级手册复刻。
5. 未做图像后处理/光学/音频/六面/语言；未改引擎/镜像；未重跑 soak。

## 5. 文件地图

- 代码：`k3ii/ui/hostparams.py`、`k3ii/ui/realscreen.py`；测试：`tests/test_ui_panel_hostsync.py`（新）。
- 报告/图片：`_analysis/m93_v27_panel_hostsync.md`；`docs/images/k3ii-v27-*.png`（4 张）；日志 `m93_*`。
- 文档：本文件、`docs/PENTAX-K3II-当前入口-v27.0-2026-12-19.md`、推进记录/计划 §9、README/审计。
