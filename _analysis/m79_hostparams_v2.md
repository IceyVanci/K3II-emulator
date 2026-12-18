# m79 · v23.0 宿主参数目录 v2（16 项 / 5 组）与动态渲染

> 日期：2026-12-19 凌晨场（Asia/Shanghai）；goal `goal-1618a6f4-6c72-4dc7-bd33-dab45bc43398`（v23.0）。
> 基线：v22.0 收口 HEAD `8abbe25`（代码/测试 `86babac`），541 tests。
> 范围：`k3ii/ui/hostparams.py`、`k3ii/ui/realscreen.py`；测试 `tests/test_ui_hostparams.py`（8 tests）、`tests/test_ui_realscreen.py`（仅 AST 白名单）。

## 0. 一句话

把 v22 的 4 个曝光参数扩为 **16 个宿主参数 / 5 组**（曝光 5、测光·对焦 2、色彩·效果 4、画质 3、驱动·闪光 2）；
未调整时默认渲染逐字节不变（v22 hash 对照全部相同）；每个新参数 changed 后至少有一处可见文本/pixel 变化。
仍为**宿主演示示意值**：不是固件/机内状态，不写检查点/镜像/引擎。

## 1. 参数目录（16 项）

| 组 | key | 中文标签 | 档位数 | 默认（手册示例/默认） | changed 后的落点 |
|---|---|---|---:|---|---|
| 曝光 | exposure_mode | 曝光模式 | 8：P/Sv/Tv/Av/TAv/M/B/X | P | Status 左上 / LV 左上（长模式缩字号）；Info selection 底层 |
| 曝光 | shutter | 快门速度 | 14：1/8000…1″ | 1/4000 | Status / LV / Info（v22 已有） |
| 曝光 | aperture | 光圈 | 7：F 2.8…F 22 | F 5.6 | Status / LV（去空格 F8.0）/ Info |
| 曝光 | iso | ISO | 9：100…25600 | 12800 | Status / LV / Info；5 位 ISO 时 ISO AUTO 标签按实宽右移防重叠 |
| 曝光 | ev | 曝光补偿 | 13：-3.0…+3.0（中间 ±0.0） | +1.0 | Status `+1.0` / LV `+1.0EV`（补 EV）/ Info |
| 测光·对焦 | metering | 测光方式 | 3：MULTI/CENTER/SPOT | SPOT | Status 中右（#14）文本 |
| 测光·对焦 | focus | 对焦方式 | 3：AF.S/AF.C/MF | AF.S | Status 中左（#15）文本 |
| 色彩·效果 | wb | 白平衡 | 18：AWB, MAWB, DAYLIGHT, SHADE, CLOUDY, FL-DAY, FL-WHITE, FL-COOL, FL-WARM, TUNGSTEN, FLASH, CTE, MWB1..3, CT1..3 | AWB | Status 中右文本；LV 顶栏文本（长名用 LIVEVIEW_WB_SHORT 缩写） |
| 色彩·效果 | wb_fine | 白平衡微调 | 7：WB ±0, WB G1 A1, G2 A2, G3 A3, M1 B1, M2 B2, M3 B3 | WB G1 A1 | Status 右下文本 |
| 色彩·效果 | custom_image | 自定义影像 | 11：BRIGHT, NATURAL, PORTRAIT, LANDSCAPE, VIBRANT, RADIANT, MUTED, BLEACH, REVERSAL, MONO, CROSS | BRIGHT | Status 顶部 host 注记 `CUSTOM …` |
| 色彩·效果 | filter | 数字滤镜/HDR | 5：HDR AUTO, HDR 1, HDR 2, HDR 3, OFF | HDR AUTO | LV 顶栏 `filter` 文本（默认沿用手册示例 HDR AUTO）；Status 注记 `FILTER …` |
| 画质 | format | 文件格式 | 3：RAW, JPEG, RAW+ | RAW | LV 底栏 `format` 文本（非 RAW 用 10pt 防碰卡槽框）；Status 注记 `FORMAT …` |
| 画质 | jpeg_pixels | JPEG 像素 | 4：24M, 14M, 6M, 2M | 24M | Status 注记 `PIXELS …` |
| 画质 | jpeg_quality | JPEG 品质 | 3：BEST, BETTER, GOOD | BEST | Status 注记 `QUALITY …` |
| 驱动·闪光 | drive_mode | 驱动模式 | 11：SINGLE, CONT-H, CONT-M, CONT-L, TIMER12, TIMER2, REMOTE, BRACKET, MLU, MULTI, INTERVAL | SINGLE | Status 注记 `DRIVE …` |
| 驱动·闪光 | flash_mode | 闪光模式 | 6：AUTO, AUTO-R, ON, ON-R, SLOW, SLOW-R | AUTO | Status 注记 `FLASH …` |

值名来自 `_analysis/refs/k-3-2.txt`（手册菜单文字层；见计划 v23.0 §3 / `m78`）；屏幕只用短值；不是读机。

## 2. 数据模型（`k3ii/ui/hostparams.py`，纯 Python，无 import）

- `PARAM_GROUPS`：5 组 `(group_id, 中文组名, keys)`；`PARAM_ORDER` = 展平 16 键；`GROUP_OF`/`GROUP_LABELS`；`PARAM_SPECS` 顺序 == `PARAM_ORDER`（assert）。
- `STATUS_NOTE_FIELDS`：7 个无独立文本字段的项（custom_image / filter / format / jpeg_pixels / jpeg_quality / drive_mode / flash_mode）与注记标签；`LIVEVIEW_SHARED` 仅存量键。
- `HostParams`：`index/value/count/step/is_changed/changed_keys/reset_key/reset/status_values/liveview_overrides/rows/group_rows`。
  * `step(key, ±delta)`：索引 clamp 到端点（可一次多格；端点不变返回 False）；未知 key `KeyError`。
  * `reset_key(key)`：只重置这一项；`reset()`：16 项回默认。
  * `status_values()`：16 键完整字典；默认即各 `PARAM_SPECS[k]['default']`。
  * `liveview_overrides()`：仅已改且 LV 有文本字段的键，顺序 exposure_mode/shutter/aperture/iso/ev/wb/filter/format；aperture 去空格、ev 末尾加 `EV`；未改任何 → `{}`。非 LV 参数（metering/focus/wb_fine/custom_image/jpeg_*/drive/flash）不进入 LV override。
  * `rows()`：16 行，含 key/label/value/group/changed/can_prev/can_next/index/count；`group_rows()` 按 5 组返回 `(gid, glabel, rows)`。
- `STANDBY_EXAMPLE` / `LIVEVIEW_EXAMPLE` 原文**未改**；默认值由 `PARAM_SPECS` 提供。

## 3. 渲染接线（`k3ii/ui/realscreen.py`）

- `render_status(values=None)`：`ex = STANDBY_EXAMPLE + 16 项默认 + values`；此前硬编码的 `P` 改读 `ex['exposure_mode']`（默认 P 时同一调用）；metering/focus/wb/wb_fine 已有读 ex 的位置直接生效。
- **host 注记**：`_host_note_text(ex)` 只在 7 项任一偏离默认值时返回 `TAG VALUE · …`；`_draw_host_note` 把它折行画在 Status 顶栏空区（x=132 起，maxw≈208，避开 filter pad 与 wifi 弧线）。全默认 → 空串、不画 → 默认像素不变。
  * 正常 Windows 字体用 ` · ` 分隔（最多 2–3 行）；无字体回退（位图较宽）时若超 3 行，改用 `host demo ` + 空格紧凑排版（7 项全 changed 仍 3 行放下，不截字段）。
- `render_liveview(values=None)`：`exposure_mode` 多字符（Sv/Tv/Av/TAv）时缩为 16pt 并下移，避免撞 flash 图标；`wb` 长名用 `LIVEVIEW_WB_SHORT = {DAYLIGHT:DAY, FL-DAY:FL-D, FL-WHITE:FL-W, FL-COOL:FL-C, FL-WARM:FL-WW, TUNGSTEN:TUNG}`（未列值原样）；`format` 非 RAW 用 10pt；ISO 非 `1600`（默认示例）时按实宽把 `ISO AUTO` 标签右移（最小 280）。默认路径保持同一调用。
- `render_info_select(values=...)` 底层调用 `render_status(values=...)`，自动随动（直接读/注记）。
- **不改**：`render_panel*`（Control Panel A/LV/C 仍 24/28、20/28 手册示例）、`render_pb_*`（Playback 仍占位+手册示例）；v23 边界。

## 4. 默认字节不变（正常字体实测 hash，v22→v23）

| 画面 | v22 = v23（默认/透传 16 项默认） |
|---|---|
| `render_status()` | `efca484d93706acca827c11f1d6df60c685ee76a6d0268956faf1617140277fa` |
| `render_liveview()` | `c174014667294538c13ab24512da1f6c623f02e0baf6e43cceb2b1d5d8962d59` |
| `render_info_select()` | `714bd8c72b5816a4cccf49e09fb342e8df55ebcbfa87c8ad65031a7b435483a8` |
| `render_panel()`（A） | `e0759a4e8bcdf3efc74c4c163a88872601646cea01e90e698da98ae4572c1c60` |
| `render_panel_lv()` | `dcf0486b6de0d52a0b9c921a7045e75535b1c47d7ab5bd65f33a545ba6576474` |
| `render_panel_c()` | `acf18b8f0e384115ab778ccd61a02c5d63cba0feee26266dc21ce04f0d1adaa5` |

> 以上 hash 均由 `tests/test_ui_hostparams.py::test_default_render_bytes_unchanged_vs_v22` 在正常字体下断言；无字体环境只断言逐字节相等。

## 5. 测试与验证

- `tests/test_ui_hostparams.py`（v22 的 5 tests 改/扩为 **8 tests**）：
  1. 目录/分组/默认/行字段/分组行；
  2. 步进/clamp/reset_key/全部 16 项 + LV 映射；
  3. 默认 hash 不变（字体存在时断言上述 hash；无字体只做逐字节相等断言）；
  4. 16 项逐项 changed→Status 可见 token/pixel 变化 + 8 项 LV 可见/其余 LV 不变；
  5. 7 项 host 注记只列 changed、全部默认不画、reset 还原；
  6. RealStatusSource adjust/reset/info/host_dial_targets/LV/单键 reset；
  7. 帮助文案（拨轮/16 项/不可点/参数调节）+ 上下文/11 键；
  8. TkApp 参数台→拨轮读数同步 + 全恢复（无 Tk 根）。
- `tests/test_ui_realscreen.py`：AST 白名单加 `hostdials`（纯逻辑，仅 import hostparams）；其余 31 tests 不改。
- 结果（2026-12-19 02:35 复核修复后本机，正常字体）：focused `realscreen 31 + hostparams 8 + hostdials 10 = 49 passed`；无字体 `44 passed, 5 skipped`（5 skip 为 realscreen 既有的字体格式守卫）；collect **554**（源 def 540）。初版 552；复核修复后 +2（hostdials）。
- 默认 4 屏渲染逐字节不变；隐藏 Tk smoke 中 16 个参数标签、5 个 tab 均建立（见 m81）。

## 6. 诚实边界 / 未做

- 16 项全部是宿主 PIL 示意值；不是固件/机内状态，不写检查点/镜像/引擎；数值仍是手册示例。
- Control Panel / Playback 未接宿主参数（仍手册示例）；EV 条/图标不随 EV 数值移动；不是像素级手册复刻。
- 参数值的中文说明只在参数台标签；屏幕用英文缩写/短值；未做多语言/主题。
- 尚未跑全量 gate / verify_evening / clean-clone（收口 m83 记录）。
