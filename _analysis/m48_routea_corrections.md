# m48：路线 A 数据/文案更正（字段表对齐手册原文、页码双标、Control Panel 措辞改正）（2026-12-17 03:0x–03:2x 本机）

> 依据：`_analysis/m47_routea_manual_next.md` §3（逐项审计）；手册 `_analysis/refs/k-3-2.txt` / PDF。
> 触发：m47 审计发现 `PANEL_ITEMS` 与手册 PDF p.14 的 28 项严重不符（漏 6 / 混入 5 项非面板项 / #9#10 对调 / #20 拆两槽 / 多处截短），而旧测试只断言 `len == 28` 测不出。
> 本轮 v18.0 G2（m48）；页码口径：**PDF = 印刷 + 2**，一律「印刷 p.X（PDF p.Y）」双标。

## 0. 一句话

`PANEL_ITEMS` 换成手册 印刷 p.12（PDF p.14）的 **28 项原文**；`STATUS_ITEMS` #3/#26 补回全文（26 项其余 24 项原本一致）；caption / info source 改双标并改正「Control Panel 按 p.14 版式复刻」的失实措辞（现如实称**宿主字段索引格 · 非手册版面**）；删掉状态屏右下角多余的电池；测试改为**逐项 golden 全等**（不再只测数量）。

## 1. 改动（k3ii/ui/realscreen.py）

| 项 | 旧 | 新（实测代码） |
|---|---|---|
| `PANEL_ITEMS` | 旧表：Recordable pictures / Drive Mode / Flash Mode / White Balance / Custom Image / Focus Method / Frame rate …（28 项但内容错） | `MANUAL_PANEL_28` 原文（m47 §3.3；txt 805–992）：… High-ISO NR、Slow Shutter Speed NR、Distortion Correction、Peripheral Illumination Correction、AF Assist Light、AF Mode/Contrast AF、Focusing area (AF point)/Focus Peaking、JPEG Recorded Pixels and Quality Level/Movie Recorded Pixels、Shake Reduction/Movie SR、AA Filter Simulator、Framerate、Current date and time、Destination。**#9 HDR Capture、#10 Pixel Shift Resolution**；#20 合并一项 |
| `STATUS_ITEMS` #3 | `"Digital Filter/HDR/Pixel Shift"` | `"Digital Filter/HDR Capture/Pixel Shift Resolution"`（手册 印刷 p.10，txt 573–575） |
| `STATUS_ITEMS` #26 | `"Operation guide"` | `"Operation guide, and number of shots during Multi-exposure, Interval Shooting or Interval Composite"`（txt 620–625） |
| `CAPTION` | `…按官方手册 p.12 版式复刻（宿主绘制 · 数值为手册示例，非固件像素）` | `…按官方手册 印刷 p.10（PDF p.12）版式近似复刻（宿主绘制 · 数值为手册示例，非固件像素）` |
| `CAPTION_PANEL` | `…按官方手册 p.14 版式复刻（宿主绘制 · 数值为手册示例，非固件像素）` | `…按官方手册 印刷 p.12（PDF p.14）的 28 项字段表绘制（宿主字段索引格 · 非手册版面）（宿主绘制 · 数值为手册示例，非固件像素）` |
| 面板画面标注 | `"Control Panel"` / `"1-28 = manual p.14"` | `"Control Panel (host)"` / `"1-28 = manual print p.12 / PDF p.14"`（明示宿主加注；手册的 Control Panel 是页标题非屏内画面） |
| 状态屏右下 | 又画了一只 `_battery(…)`（电池只在右上，m47 §3.4） | 删除重复电池 |
| `info["source"]` | `"manual p.12/p.14"` | `"manual 印刷 p.10/p.12 (PDF p.12/p.14)"` |
| 模块 docstring | 只写 PDF p.12–13 / p.14 | 双标页码 + 近似版式/索引格边界 + 注明 m47 审计 / m48 改动 |

未改（本轮不做，属拉伸）：Status 画面缺的若干图形字段（AE Lock / SR-Horizon / Flash Exposure Comp / Drive Mode / Custom Image / Operation guide 等，m47 §3.4 已列）、Control Panel 的 3 套模式真实版式（5 列格等）、EV 条刻度标签、STANDBY_EXAMPLE 的 "WB G1 A1" 写法。

## 2. 改动（tests/test_ui_realscreen.py）

- 新增 golden 常量 `MANUAL_STATUS_26` / `MANUAL_PANEL_28` 与逐项全等断言：`STATUS_ITEMS == MANUAL_STATUS_26`、`PANEL_ITEMS == MANUAL_PANEL_28`；不再只是 `len`。
- 逐项钉住 m47 的旧错：非面板项（Drive Mode / Flash Mode / White Balance / Custom Image / Focus Method）不得再出现；旧截短（Recordable pictures / Frame rate）不得回来；漏掉的 6 项必须在；#9/#10 顺序；#20 合并。
- 新增 caption / info source 双标断言（印刷 p.10 + PDF p.12；印刷 p.12 + PDF p.14；「字段」「非手册版面」）。
- 测试数：该文件 5 → **7** 条 → 收集 **510 → 512**。

## 3. 改动（run_ui.py）

- `--realscreen` help / 模块 docstring 用法 / 模式行：改「按官方手册 印刷 p.10（PDF p.12）近似复刻 Status Screen；DISP/KEY8F 切换 Control Panel（28 项字段索引格 · 非手册版面）」。
- `--selfcheck` 输出界面标注随新 caption 变化（实测 4 源全 OK）。

## 4. 实测（本机，shim 环境）

| 项 | 结果 |
|---|---|
| `pytest tests/test_ui_realscreen.py tests/test_ui_keylabels.py tests/test_ui_matrix_keys.py -q -o addopts=` | **22 passed**（1.59 s；7 + 5 + 10） |
| `pytest --collect-only` | **512 tests collected**（0.19 s） |
| `run_ui.py --selfcheck` | 4 源全 OK，exit 0；状态屏界面标注 = 新 caption（含 印刷 p.10（PDF p.12）） |
| `check_all --fast` | 见提交前复测 / 推进记录 |
| `consistency_check` | 512 项同步后一致 |

## 5. 诚实边界

- 字段表已对齐手册原文；但 Status 画面仍是**近似版式**（部分字段只列名未画图），Control Panel 画面仍是 4×7 **索引格**（非手册 3 套面板版式）——已写进 docstring / caption，不再称「按版式复刻」。
- 数值是手册示例（非机内状态）；不是固件像素；DISP 是否等同手册 INFO 仍为推断。
- 未改历史 m45 报告原文；m45 里的旧页码/旧版式措辞按「历史记录」保留。
