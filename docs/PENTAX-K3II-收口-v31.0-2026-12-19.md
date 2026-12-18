# PENTAX K-3 II 固件模拟器 · 收口 v31.0（2026-12-19 清晨场 · GFX 对标窗口显示：Control Panel #20 JPEG 像素/品质联动）

> 触发：用户 2026-12-19 02:23 指令（对标 GFX 的窗口显示功能；不做图像后处理等复杂流程；持续到 11:30、不早停）。goal `goal-1618a6f4-6c72-4dc7-bd33-dab45bc43398`（rev3；objective=v23 收口 + v24+ 窗口显示至 11:30）。
> 计划 [自主长程计划 v24.0](PENTAX-K3II-自主长程计划-v24.0-2026-12-19.md)；记录 [自主推进 v24.0](PENTAX-K3II-自主推进-v24.0-2026-12-19.md)；入口 [v31.0](PENTAX-K3II-当前入口-v31.0-2026-12-19.md)；报告 `_analysis/m98_v31_panel_jpeg20.md`；上一段 [收口 v30.0](PENTAX-K3II-收口-v30.0-2026-12-19.md)（`c713583`；611 tests）。

## 0. 一句话

把 Control Panel **#20 JPEG Recorded Pixels and Quality Level** 接入 v27 宿主联动（changed-only）：`jpeg_pixels` changed → A/LV #20 把示例 `L` 换成 host 值（14M/6M/2M）；`jpeg_quality` changed → 3 颗星换成品质文字（BETTER/GOOD）；未改/同示例仍 L + 3 星（默认字节不变）；C 的 #20 是视频 FHD/30p，不受 jpeg 字段影响。PANEL_HOST_KEYS +2；A/LV 字段映射 #20；caption/info 自动；测试 611→**613**（+2）；3 张 PNG。

## 1. 交付

- `hostparams.PANEL_HOST_KEYS` 增 `jpeg_pixels`,`jpeg_quality`（`panel_overrides` 自动）。
- `realscreen`：A/LV `PANEL_HOST_FIELD_BY_VARIANT` 增 jpeg→20；`PANEL_HOST_FIELD_LABELS` 增 `JPEG Pixels`/`JPEG Quality`；`render_panel` #20：`_px` changed 且≠'L' → `_text((205,227),value,16)` 否则 L 26；`_q` changed 且≠'BEST' → `_text((236,237),value,9)` 否则 3 sparkles；A/LV 同段；C 不变。
- caption：`宿主改值格：JPEG Pixels / JPEG Quality`（只改一个时只列对应名）；info `panel_host_fields` 自动。

## 2. 证据

- 3 PNG：`docs/images/k3ii-v31-panel-a-jpeg20-host.png`（A 14M+GOOD `F67A6DFF…9403`）、`k3ii-v31-panel-lv-jpeg20-host.png`（LV 6M+BETTER `B21AC114…1F76`）、`k3ii-v31-panel-a-jpeg2m.png`（A 2M only `C822DD8C…A389`）；目视 #20 不溢出。
- 测试 `tests/test_ui_panel_hostsync.py` +2：catalog/映射/caption/默认与 L·BEST 同字节；A 6 组改值互异且≠默认；C 忽略；RealStatusSource A→LV→C→A/2M/GOOD→像素回 24M（overrides 仅 jpeg_quality）→reset 全链路。

## 3. 验证

| 项 | 结果 | 证据 |
|---|---|---|
| collect / 源 def | **613** / **599**（v30 611/597 +2） | 本轮实测 |
| focused | **123 passed** | 本轮实测 |
| 无字体 focused | **118 passed, 5 skipped** | 本轮实测 |
| 新增测试 | `test_ui_panel_hostsync.py` +2（共 5 函数） | 报告 |
| 全量 gate（613） | **613 passed, 0 skipped, 1 warning in 368.68 s**（pytest 369.4 / verify_all 19.9 / verify_lv 10.5 / consistency 0.8）；四项 **400.6 s**；**AV 148**；wrapper **exit 0**（05:23:50–05:30:31 本机） | `_analysis/m98_gate_full_613.txt` |
| verify_evening | **exit 0 / 全部通过**（9 段 16 项 OK；最终 05:32:48 本机） | `_analysis/m98_verify_evening.txt` |
| selfcheck / demo | `--selfcheck` **exit 0、自检结果全部通过**（4 源 OK）；`run_demo.py --fast` **exit 0** | `_analysis/m98_selfcheck.txt`、`m98_demo_fast.txt` |
| 文档门禁 | doc audit 162/162/0；consistency 全部一致（最终复跑 06:1x） | 本轮实测 |
| clean-clone | HEAD `88d117b`：**zip 8,746,696 B；初始 3990 = tracked 3988 + 2**；collect **613**（1.36 s）；selfcheck 全部通过（exit 0，2.9 s）；focused **123 passed**（exit 0，5.6 s）；`--fast` **31.0 s** 四项 OK（pytest SKIP，30.9 s）；demo `--fast` exit 0；副本 `F:\gfx100s-emulator\_audit_cleanclone_v31_final` | `_analysis/m98_clean_clone_v31_final.md` |

## 4. 诚实边界 / 未做

1. 宿主绘制示例 changed-only：host 默认 `jpeg_pixels=24M`/`jpeg_quality=BEST` 未改时面板仍示例 `L` + 3 星；改回默认回示例；不反推相机实际。
2. 品质映射为文字（BETTER/GOOD；BEST 为默认不显示）而非星数；像素显示 host 值（14M/6M/2M）而非 L/M/S 代号；宿主示意，不是固件枚举。
3. 只映射 A/LV #20；C 的 #20 属 FHD/30p 视频字段，不映射 jpeg；其它字段仍手册示例。
4. 无图像后处理/光学/音频/六面；未改引擎/镜像/检查点；未跑 soak。

## 5. 文件

- 代码：`k3ii/ui/hostparams.py`、`k3ii/ui/realscreen.py`；测试：`tests/test_ui_panel_hostsync.py`；图片 `docs/images/k3ii-v31-*.png`（3 张）；报告 `_analysis/m98_v31_panel_jpeg20.md`；日志 `m98_*`。
- 文档：本文件、`docs/PENTAX-K3II-当前入口-v31.0-2026-12-19.md`、推进记录/计划 §9、README/审计。
