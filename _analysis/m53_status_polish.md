# m53：打磨2 —— Status Screen 近似版式按手册 印刷 p.10（PDF p.12）图修正 + 字段覆盖诚实清单（2026-12-17 03:3x 本机；04:0x m56 更正）

> 依据：m47 §3.4（Status 渲染版式偏差/缺口）；手册 `_analysis/refs/k-3-2.txt` / PDF（印刷 p.10 / PDF p.12 画面，`m47_routea_p12_status_full_hi.png` 对照）。
> 本轮 v18.0 打磨（非 G 门禁项）。前置 m48–m52。

## 0. 一句话

按手册 印刷 p.10（PDF p.12）画面修 5 处近似：顶栏右侧顺序改为 **Wi-Fi → GPS/LOG → SR ON → 电池**；去掉顶栏弧线、把 e-dial 弧线移到 **ISO 行**左侧；EV 条标签改 **-5 4 3 2 1 ▲ 1 2 3 4 +5**（无 0）；**+1.0 前补 ± 小图标**（#19 闪光曝光补偿）；**2000 前补卡/存储图标**。新增 `STATUS_LIST_ONLY` 与测试。

**m56 更正（经 m55 diff-reviewer 依手册 p.12 编号图）**：26 项中 **23 项有近似呈现、3 项只列名未画**（#3 `Digital Filter/HDR Capture/Pixel Shift Resolution`、#21 `Drive Mode`、#24 `Custom Image`）；m53 初版误写「5 项只列名/21 项有呈现」——把 **#2 AE Lock（顶栏星标）**、**#26 Operation guide（右下卡图标+2000）** 错算成未画（#11 EV 补偿在 EV 框左上 ±，也已画）。详见 §6。status/select 页 sha 变化（见 §4）。测试 517→**518**。

## 1. 改动（k3ii/ui/realscreen.py）

| 项 | 改前 | 改后（m53） |
|---|---|---|
| 顶栏右侧 | LOG/GPS 并排 + 顶部弧线(dial) + wifi@429 + battery；无 SR 指示 | `_wifi(d,360,15)` → 竖排 `GPS/LOG` (x380) → `SR/ON` (x414) → battery(452)（手册顺序：4→5→6→7）；去掉顶部 `_dial(106,18)` |
| e-dial 弧线 | 顶部 + 快门 + 光圈 三处（ISO 行没有） | 快门、光圈、**ISO 行左侧** `_dial(d,256,136,9)`；ISO/AUTO 文字右移 (270) 避让 |
| EV 条刻度标签 | `-5` / `0` / `+5` | `-5 4 3 2 1` + 中央三角（i=5 无字）+ `1 2 3 4 +5`（7px；i 按 274+17i 与 tick 对齐） |
| #19 闪光曝光补偿 | 只有 `+1.0` 文本 | RAW 行右侧加 ± 小框图标 (190,246)-(208,258) 后接 `+1.0`（手册画面：RAW 12345 后 ± 图标 + 1.0） |
| #6 SR/Horizon | 无 | `SR/ON` 小字（x414，顶栏；与手册 SR ON 图标同区） |
| 底右 | 只有 `2000`（m48 已删多余电池） | `2000` 前加卡/存储小框图标 (394,286)-(414,302) |
| 诚实清单 | 只笼统写「图形只画了一部分」 | 新增 `STATUS_LIST_ONLY`（m56 更正为 3 项，见 §2/§6）+ docstring 写「23 项有近似呈现、3 项只列名未画」 |

未改（m56 口径）：`_sparkle` 星标（按手册 p.12 编号图为 **#2 AE Lock**，m56 起计为已画）；`wb_fine="WB G1 A1"` 写法；`AF box/AF.S/SPOT/AWB/闪电/` 等其它近似保持（#14 SPOT 与 #23 AF 框相对编号图位置对调，已注明近似）。

## 2. 字段覆盖诚实清单（m56 更正版）

- 手册 26 项原文（`STATUS_ITEMS`）中：**23 项有近似图形/文字**：#1 P、#2 顶栏星标、#4 wifi、#5 GPS/LOG、#6 SR ON、#7 电池、#8 e-dial 弧线、#9 快门、#10 光圈、#11 EV 框 ± + EV 条（弱，无数值）、#12 EV 条、#13 ISO、#14 SPOT、#15 AF.S、#16 卡槽 1/2、#17 RAW/JPEG、#18 12345×2、#19 +1.0 + ± 框、#20 WB G1 A1、#22 AWB、#23 AF 框、#25 闪电、#26 右下卡图标 + 2000。
- `STATUS_LIST_ONLY`（**3 项**，只列名未画；均与 `STATUS_ITEMS` 逐字相等）：
  1. `Digital Filter/HDR Capture/Pixel Shift Resolution`（#3）
  2. `Drive Mode`（#21）
  3. `Custom Image`（#24）
- 依据（m56 更正）：m47 §3.4 是对旧 render 的缺口初判；m55 独立审查对照手册 p.12 编号图确认 **#2=顶栏星标、#26=右下卡图标+2000、#11=EV 框左上 ±**（m53 已画/已在）；真正无对应图元的是 **#3、#21、#24**。另：#14 AE Metering(SPOT) 与 #23 AF 框相对编号图位置对调（近似，两者可辨）；星标归属按编号图计，不再说「无法确认」。`#6/#19` 在 m53 补上近似呈现，从缺口清单移除。

## 3. 测试

`tests/test_ui_realscreen.py` 新增 `test_status_drawn_field_coverage_is_honest`：
- `STATUS_LIST_ONLY` 无重复、**3 项**、是 `STATUS_ITEMS` 的真子集；其余 **23 项** = drawn；#3/#21/#24 在 list-only；**#2 AE Lock、#26 Operation guide(全文) 在 drawn**（m56）；#19 在 drawn。
- 该文件 12→**13** 条；总收集 **517 → 518**。

## 4. 实测

- `pytest tests/test_ui_realscreen.py -q -o addopts=` → **13 passed**（0.24 s）；`--collect-only` → **518**。
- 预览 `_analysis/refs/m53_status_preview.png` 已目视：顶栏 wifi→GPS/LOG→SR/ON→battery；EV 标签完整；ISO 行弧线；± 小框在 +1.0 前；右下卡图标 + 2000。
- **页 sha 变化**：status `91178efa570e → cb26651370cb`；select（以 status 为底）`fba7143d9781 → 88d332755a23`；panel 保持 `1b3f115698f8`；liveview 保持 `09a3a2392a17`（m53 时点；**m56** 竖线右移后 liveview 变 `c17401466729`，其它三页不变）。
  - m51 报告里的 status/select/panel sha 是 m51/m52 当时的事实；`m51_click_probe.py` 的 `rs_pages()` 用渲染函数现算，重跑会自动用新 sha，不需要改。
- `check_all --fast` / consistency：见提交前复测（预期 33s 四绿；518 同步）。

## 5. 边界

- 仍是**宿主近似**（非像素级、非真机截图、非固件像素）；数值是手册示例。
- **3 个**只列名字段未画（#3/#21/#24）；#2 星标按手册编号图计为 AE Lock 已画；#11 只有 ± 符号+EV 条、无数值；#14/#23 位置对调属近似。EV 条/图标位置是照页图近似。
- 手册 p.14 的 Control Panel 真版式（3 套模式非等格）仍未做（拉伸）。

## 6. 更正记录（m56，2026-12-17 04:0x，经 m55 独立审查）

| 项 | m53 初版（错误） | m56 更正 |
|---|---|---|
| 只列名未画 | 5 项（含 AE Lock、Operation guide 全文） | **3 项**：Digital Filter/HDR Capture/Pixel Shift Resolution、Drive Mode、Custom Image |
| 有近似呈现 | 21 项 | **23 项**（#2 星标=AE Lock、#26 右下卡图标+2000=Operation guide、#11 EV 框 ±） |
| 星标 | 「归属无法确认 — 不计入已画」 | 按手册 p.12 编号图 = #2 AE Lock，计为已画 |
| 依据 | m47 §3.4 初判 + 自查 | m47 + **m55 diff-reviewer 对 `m47_routea_p12_status_annot.png` 编号图的复核** |

代码 `STATUS_LIST_ONLY`、docstring、`tests/test_ui_realscreen.py::test_status_drawn_field_coverage_is_honest`、README §0.5.2、入口/推进记录均已同步为 3/23（m56）。渲染像素本身未因此改动（仅 Live View 竖线右移、Panel 字体回退守护等见 `m56_review_fixes.md`）。

## 7. 追记（m59，v19.0，2026-12-17 18:5x）

- **m59 已补上 #3（竖片+方框+斜笔）、#21（盾形徽章+内框）、#24（照片+8 辐色轮）的近似图形**，并加 pixel guard；`STATUS_LIST_ONLY = ()` → **26/26 均有近似呈现**（m56 的 3 项缺口清零）。#11 由裸 ± 改为对角分割方框（无数值）；#14/#23 不换位（按可见 SPOT 内容归属，引线矛盾见 m59 报告 §3）。status sha `cb26651370cb → efca484d9370`、select `88d332755a23 → 714bd8c72b58`；测试 518→**519**。见 `m59_status_icons_design.md` / `m59_status_icons.md`。本文件 §2 的 3/23 与 §6 记录为 m53/m56 时点事实。
