# m98 · v31.0 GFX 对标窗口显示：Control Panel #20 宿主联动（JPEG 像素 / 品质）

> 日期：2026-12-19 清晨场（05:21–05:3x，Asia/Shanghai）；goal `goal-1618a6f4-6c72-4dc7-bd33-dab45bc43398`；基线 v30.0 `c713583`/（v30 clean 报告稍后）；607→611→**613 tests**。
> 仍是宿主绘制 Control Panel 的文本格联动（changed-only，v27 口径）；不是固件/机内、无图像后处理。

## 0. 一句话

把 Control Panel 的 **#20「JPEG Recorded Pixels and Quality Level」** 接入 v27 的 changed-only 宿主联动：`jpeg_pixels` changed → A/LV 的 #20 把示例 `L` 换成 host 值（14M/6M/2M）；`jpeg_quality` changed → 把示例的 3 颗星换成品质文字（BETTER/GOOD）；默认未改仍 `L + 3 星`（逐字节不变）。`PANEL_HOST_KEYS` 增两键；`PANEL_HOST_FIELD_BY_VARIANT` A/LV #20；`PANEL_HOST_FIELD_LABELS` 增 JPEG Pixels / JPEG Quality；C 的 #20 是视频 FHD/30p，不受 jpeg 字段影响（C 仍只 exposure_mode/filter）。测试 611→**613**（+2）；3 张 PNG。

## 1. 实现

- `hostparams.PANEL_HOST_KEYS = (exposure_mode, focus, filter, format, jpeg_pixels, jpeg_quality)`；`panel_overrides()` 自动包含两键（仅 changed）。
- `realscreen.PANEL_HOST_FIELD_BY_VARIANT`: A/LV 增 `jpeg_pixels:20, jpeg_quality:20`；C 不变；`PANEL_HOST_FIELD_LABELS` 增 `JPEG Pixels` / `JPEG Quality`；`panel_host_fields/caption` 自动工作。
- `render_panel` #20（原 L + 3 sparkles）：`_px=vals.get('jpeg_pixels')`：非 None 且 ≠ 'L' → `_text((205,227), value, 16)`；否则原 L 26。`_q=vals.get('jpeg_quality')`：非 None 且 ≠ 'BEST' → `_text((236,237), value, 9)`；否则 3 sparkles。默认/同示例（L/BEST）→ 旧字节；A/LV 同段代码；C 未动。
- caption 例：A/LV changed 两键 → `宿主改值格：JPEG Pixels / JPEG Quality（仅 changed 项覆盖手册示例）`；只改像素 → JPEG Pixels；只改品质 → JPEG Quality。info `panel_host_fields` 同。

## 2. 证据

- `docs/images/k3ii-v31-panel-a-jpeg20-host.png`（A：jpeg_pixels=14M、jpeg_quality=GOOD；480×320；`F67A6DFF28C01FF1C67E5FBC6FC6263F621A97C33D37294DFF029C6643439403`）
- `docs/images/k3ii-v31-panel-lv-jpeg20-host.png`（LV：6M、BETTER；`B21AC114701D50E93FE50BFFBADA2AFAEC53833B817D3816AFEC25A152331F76`）
- `docs/images/k3ii-v31-panel-a-jpeg2m.png`（A：2M only，品质保持示例 3 星；`C822DD8C563A0F8E2F77C7C228B561AE8FC5B7802D00B18744303D4E5262A389`）
- 目视：A #20 显示 `14M` + 小字 `GOOD`，不溢出 rect (196,214)-(284,262)；LV 显示 `6M` + `BETTER`；2M-only 保留 3 星；其它格不变。
- 测试 `test_ui_panel_hostsync.py` 新 2：① catalog/PANEL_HOST_KEYS/映射/caption（A/LV fields 20，C 空；caption 两字段）；默认与同示例 L/BEST 字节不变；6 组 A 改值/组合彼此不同且 ≠默认；C 对 jpeg 改值字节=默认；② RealStatusSource 全链路：A 改 jpeg_pixels→14M/jpeg_quality→BETTER → info overrides/fields/caption/PNG==render_panel(values)；4WR→LV 同；4WR→C fields 空/caption 默认/bytes 默认；4WL×2 回 A，改 2M/GOOD；再把像素改回默认 24M → overrides 仅 jpeg_quality、fields {jpeg_quality:20}、caption 仅 JPEG Quality、bytes==render_panel(values={'jpeg_quality':'GOOD'})；reset 回默认 bytes/caption。

## 3. 测试/计数

- collect **613**；源 def **599**；focused **123 passed**；无字体 **118 passed, 5 skipped**。
- 既有 panel 默认 hash/文字金标未变（全部既有 test_ui_realscreen/test_ui_hostparams 通过）。
## 6. 全量验证（提交前）

- **613 passed, 0 skipped, 1 warning in 368.68 s**（pytest 369.4 / verify_all 19.9 / verify_lv 10.5 / consistency 0.8）；四项 **400.6 s**；AV 148；wrapper **exit 0**（05:23:50–05:30:31）→ `_analysis/m98_gate_full_613.txt`。
- collect 613 / 源 def 599；focused **123 passed**；无字体 **118 passed, 5 skipped**；doc audit 162/162/0；consistency 一致。
- verify_evening/selfcheck/demo/clean-clone 见 `PENTAX-K3II-收口-v31.0-2026-12-19.md` 与推进记录。

## 4. 诚实边界

- #20 是宿主绘制示例：changed-only（host `jpeg_pixels` 默认 24M、`jpeg_quality` 默认 BEST，未改时面板仍示例 `L` + 3 星，不显示 24M/BEST）；把 host 改回默认即回示例；不反推相机实际设置。
- 品质映射为**文字**（BETTER/GOOD；BEST 为默认不出现）而非星数；像素改值显示 host 值（14M/6M/2M），并非 `L/M/S` 尺寸代号；都是宿主示意，不是固件枚举/相机菜单。
- C 变体的 #20 是 FHD/30p 视频字段，不映射 jpeg；其余 Control Panel 字段保持手册示例；无图像后处理/引擎/镜像/检查点变更。

## 5. 文件

- 代码：`k3ii/ui/hostparams.py`、`k3ii/ui/realscreen.py`；测试：`tests/test_ui_panel_hostsync.py`（+2）；图片 `docs/images/k3ii-v31-*.png`（3 张）；脚本 `_analysis/refs/v31_jpeg20_demo.py`（ignored）。
- 文档：本报告、入口/收口 v31.0、推进/计划/README/审计。
