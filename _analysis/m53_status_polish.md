# m53：打磨2 —— Status Screen 近似版式按手册 p.10 图修正 + 字段覆盖诚实清单（2026-12-17 03:3x 本机）

> 依据：m47 §3.4（Status 渲染版式偏差/缺口）；手册 `_analysis/refs/k-3-2.txt` / PDF（印刷 p.10 / PDF p.12 画面，`m47_routea_p12_status_full_hi.png` 对照）。
> 本轮 v18.0 打磨（非 G 门禁项）。前置 m48–m52。

## 0. 一句话

按手册 p.10 画面修 5 处近似：顶栏右侧顺序改为 **Wi-Fi → GPS/LOG → SR ON → 电池**；去掉顶栏弧线、把 e-dial 弧线移到 **ISO 行**左侧；EV 条标签改 **-5 4 3 2 1 ▲ 1 2 3 4 +5**（无 0）；**+1.0 前补 ± 小图标**（#19 闪光曝光补偿）；**2000 前补卡/存储图标**。新增 `STATUS_LIST_ONLY`（5 项只列名未画：AE Lock / Digital Filter/HDR Capture/Pixel Shift Resolution / Drive Mode / Custom Image / Operation guide 全文）与测试，**26 项中 21 项有近似呈现**；status/select 页 sha 变化（见 §4）。测试 517→**518**。

## 1. 改动（k3ii/ui/realscreen.py）

| 项 | 改前 | 改后（m53） |
|---|---|---|
| 顶栏右侧 | LOG/GPS 并排 + 顶部弧线(dial) + wifi@429 + battery；无 SR 指示 | `_wifi(d,360,15)` → 竖排 `GPS/LOG` (x380) → `SR/ON` (x414) → battery(452)（手册顺序：4→5→6→7）；去掉顶部 `_dial(106,18)` |
| e-dial 弧线 | 顶部 + 快门 + 光圈 三处（ISO 行没有） | 快门、光圈、**ISO 行左侧** `_dial(d,256,136,9)`；ISO/AUTO 文字右移 (270) 避让 |
| EV 条刻度标签 | `-5` / `0` / `+5` | `-5 4 3 2 1` + 中央三角（i=5 无字）+ `1 2 3 4 +5`（7px；i 按 274+17i 与 tick 对齐） |
| #19 闪光曝光补偿 | 只有 `+1.0` 文本 | RAW 行右侧加 ± 小框图标 (190,246)-(208,258) 后接 `+1.0`（手册画面：RAW 12345 后 ± 图标 + 1.0） |
| #6 SR/Horizon | 无 | `SR/ON` 小字（x414，顶栏；与手册 SR ON 图标同区） |
| 底右 | 只有 `2000`（m48 已删多余电池） | `2000` 前加卡/存储小框图标 (394,286)-(414,302) |
| 诚实清单 | 只笼统写「图形只画了一部分」 | 新增 `STATUS_LIST_ONLY` 5 项（见 §2）+ docstring 写「21 项有近似呈现、5 项只列名未画」 |

未改：`_sparkle` 星标（手册顶栏也有星形，但字段归属无法从页图确认 — 不计入已画）；`wb_fine="WB G1 A1"` 写法；`AF box/AF.S/SPOT/AWB/闪电/` 等其它近似保持。

## 2. 字段覆盖诚实清单（m53）

- 手册 26 项原文（`STATUS_ITEMS`）中：**21 项有近似图形/文字**（P、wifi、GPS/LOG、SR ON、电池、e-dial 弧线、快门、光圈、EV 条、ISO、SPOT、AF.S、卡槽 1/2、RAW/JPEG、12345、+1.0+±、WB G1A1、AWB、AF 框、闪电…）。
- `STATUS_LIST_ONLY`（5 项，只列名未画；全部与 `STATUS_ITEMS` 逐字相等）：
  1. `AE Lock`
  2. `Digital Filter/HDR Capture/Pixel Shift Resolution`
  3. `Drive Mode`
  4. `Custom Image`
  5. `Operation guide, and number of shots during Multi-exposure, Interval Shooting or Interval Composite`
- 依据：m47 §3.4 指出 AE Lock / Operation guide 等无对应图元；#3/#21/#24 的顶部星标/小图元归属无法从示意图确认（不硬说）。#6/#19 在 m53 补上近似呈现，从缺口清单移除。

## 3. 测试

`tests/test_ui_realscreen.py` 新增 `test_status_drawn_field_coverage_is_honest`：
- `STATUS_LIST_ONLY` 无重复、5 项、是 `STATUS_ITEMS` 的真子集；其余 **21 项** = drawn；AE Lock/Operation guide(全文) 在 list-only；#6 与 #19 不再属于 list-only。
- 该文件 12→**13** 条；总收集 **517 → 518**。

## 4. 实测

- `pytest tests/test_ui_realscreen.py -q -o addopts=` → **13 passed**（0.24 s）；`--collect-only` → **518**。
- 预览 `_analysis/refs/m53_status_preview.png` 已目视：顶栏 wifi→GPS/LOG→SR/ON→battery；EV 标签完整；ISO 行弧线；± 小框在 +1.0 前；右下卡图标 + 2000。
- **页 sha 变化**：status `91178efa570e → cb26651370cb`；select（以 status 为底）`fba7143d9781 → 88d332755a23`；panel 保持 `1b3f115698f8`；liveview 保持 `09a3a2392a17`。
  - m51 报告里的 status/select/panel sha 是 m51/m52 当时的事实；`m51_click_probe.py` 的 `rs_pages()` 用渲染函数现算，重跑会自动用新 sha，不需要改。
- `check_all --fast` / consistency：见提交前复测（预期 33s 四绿；518 同步）。

## 5. 边界

- 仍是**宿主近似**（非像素级、非真机截图、非固件像素）；数值是手册示例。
- 5 个只列名字段未画；顶部星标虽画了但不主张归属。EV 条/图标位置是照页图近似。
- 手册 p.14 的 Control Panel 真版式（3 套模式非等格）仍未做（拉伸）。
