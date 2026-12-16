# m48 独立复核：K-3 II 手册字段表（m47 转写与页码）

- 角色：task-3 · table-verifier；日期：2026-12-17；仓库：`F:\gfx100s-emulator\pentax`。
- 写入范围：本文件是唯一交付；只在已 .gitignore 的 `_analysis/refs/` 下新增临时读图脚本/裁剪（`m48_*`），未改 `k3ii/`、`tests/`、`docs/` 或其它 `_analysis` 文件；未跑 pytest / check_all。

## 0. 结论（先看）

1. **没有发现 m47 的转写错误。** 五组待核清单逐项与原文一致：PANEL 28/28、STATUS 26/26、LIVEVIEW 26/26、INFO_SELECT 4/4 + 2/2；**同 80、异 0、缺 0、多 0**。大小写、连字符、斜杠、`and`、`Framerate`、`Movie SR`、`Focus Peaking`、`AE Lock` 等全部正确。
2. **页码映射 4/4 确认「是」**：Status Screen → PDF p.12 / 印刷 p.10；Live View → PDF p.13 / 印刷 p.11；Control Panel → PDF p.14 / 印刷 p.12；Shooting Info Display selection → PDF p.15 / 印刷 p.13。**PDF = 印刷 + 2**。m47 §1 的映射正确。
3. **golden 口径**：采用与 m47 相同的「去页码」规范化——删除 `(p.N)`、把页码后的斜杠与前词之间的空格规范掉（`Digital Filter (p.58)/HDR…` → `Digital Filter/HDR…`）、把跨行断词连字符拼回（`fine-` + `tuning` → `fine-tuning`）；保留原文大小写、括号、`and` 与顺序。**含页码的逐字原文**另列在每张表「原文」列。
4. 独立性：先按手册印刷编号（1..N）从 `k-3-2.txt` 重建清单，再用 PyMuPDF 抽取 PDF 文本块/坐标与 4× 页图裁剪交叉确认编号、顺序和 4+2 分组；之后才与 m47 的表逐项比对。不是照抄 m47。

## 1. 方法与证据链

- 文本：`_analysis/refs/k-3-2.txt`（120 页，`===== PAGE N =====` 的 N 是 PDF 页序；本文行号均为该文件 1-based 行号）。
- PDF：`_analysis/refs/k-3-2.pdf`（PyMuPDF 2.2，120 页，页面 468×397 pt）；`get_text("blocks")` 文本与 txt 一致；取 4× clip 裁剪逐张看图（下表「页图」= `_analysis/refs/pages/p12..p15.png` 及 `_analysis/refs/m48_crop_*.png` 裁剪）。
- 注意：txt 是双栏/多栏抽取，**行序不等于编号顺序**（如 p.12 的 1..13 与 14..26 交错出现）。本复核按每项前的印刷数字重排为 1..N，而不是按 txt 出现顺序。
- 页图只用于确认「数字↔文本」配对、顺序、4+2 分组；**没有任何 golden 字符串是只靠页图读出的**——每条在 txt 都有逐行来源（见各表「txt 文本行/编号行」）。
- 交叉检查：把 PDF 文本去掉 `(p.N)` 并规范空白/斜杠/断词后，80 条的 `N + golden` 全部命中；再用 4× 截图人工确认了 1..28（p.14 左列 1–18、右列 19–28）、1..26（p.12 左列 1–13、右列 14–26）、1..26（p.13）、以及 p.15 上下两组选项。

### 页码 / PDF↔印刷 映射（待核 E）

| 屏 / 表 | `===== PAGE N =====` 行 | PDF 页 | 印刷页 | 印刷页号 txt 行（值） | 页图页脚 |
|---|---:|---:|---:|---|---|
| Status Screen（26 项） | 497 | 12 | 10 | 500 值 `10` | p12.png 左下「10」 |
| Live View（26 项） | 680 | 13 | 11 | 682 值 `11` | p13.png 右下「11」 |
| Control Panel（28 项） | 791 | 14 | 12 | 794 值 `12` | p14.png 左下「12」 |
| Shooting Info Display selection（4+2 标签） | 995 | 15 | 13 | 997 值 `13` | p15.png 右下「13」 |

**结论：四点全「是」，PDF = 印刷 + 2。** 即：Status=PDF p12/印刷 p10；Live View=PDF p13/印刷 p11；Control Panel=PDF p14/印刷 p12；selection=PDF p15/印刷 p13。相关页标题分别在 txt 514（Monitor Display）、687（Live View）、804（Control Panel）、1004（Shooting Info Display）。

补充：p.15 的页标题是 `Shooting Info Display`（txt 1004）；`Shooting Info Display selection screen` 是 p.12 底部缩略图的标注（txt 560–561；页图标 "selection screen"）。p.12 是 26 项 Status 表 + 该缩略图，p.15 才是 selection 的完整 4+2 说明表。m47 这一口径正确。

## 2. 待核 A：Control Panel 28 项（PDF p.14 / 印刷 p.12）

- 表题：txt 804 `Control Panel`；编号清单起于 805（号 `1`），止于 992（`AA Filter Simulator (p.61)`）；整页清单范围 **txt 805–992**。
- 序号为手册印刷的 1..28；p.14 页图（`p14.png`，及 4× 裁剪 `m48_crop_p14_list_left_top.png`、`...left_bottom.png`、`...right_top.png`、`...right_bottom.png`）显示左列 1–18、右列 19–28，逐项与 txt 对上。
- 手册声明「The items that can be selected vary depending on the current camera setup.」（txt 797–798）；28 项是总表，具体模式不一定全部出现。

| # | golden（去页码） | 原文（txt，含页码；换行/断词已拼回） | txt 文本行 | 编号行 |
|---:|---|---|---:|---:|
| 1 | Function name | Function name | 806 | 805 |
| 2 | Setting | Setting | 810 | 809 |
| 3 | Card slot number | Card slot number | 815 | 814 |
| 4 | Number of recordable still pictures/Movie recordable time | Number of recordable still pictures/Movie recordable time | 817-819 | 816 |
| 5 | ISO AUTO Setting | ISO AUTO Setting (p.41) | 827 | 826 |
| 6 | Highlight Correction | Highlight Correction (p.59) | 829-830 | 828 |
| 7 | Shadow Correction | Shadow Correction (p.59) | 837-838 | 836 |
| 8 | Digital Filter | Digital Filter (p.58) | 844 | 843 |
| 9 | HDR Capture | HDR Capture (p.59) | 846 | 845 |
| 10 | Pixel Shift Resolution | Pixel Shift Resolution (p.60) | 848-849 | 847 |
| 11 | High-ISO NR | High-ISO NR (p.42) | 808 | 807 |
| 12 | Slow Shutter Speed NR | Slow Shutter Speed NR (p.39) | 812-813 | 811 |
| 13 | Distortion Correction | Distortion Correction (p.60) | 821-822 | 820 |
| 14 | Peripheral Illumination Correction | Peripheral Illumination Correction (p.60) | 824-825 | 823 |
| 15 | AF Assist Light | AF Assist Light (p.44) | 832 | 831 |
| 16 | AF Mode/Contrast AF | AF Mode (p.44)/Contrast AF (p.46) | 834-835 | 833 |
| 17 | Focusing area (AF point)/Focus Peaking | Focusing area (AF point) (p.45)/Focus Peaking (p.46) | 840-842 | 839 |
| 18 | Memory Card Options | Memory Card Options (p.37) | 851-852 | 850 |
| 19 | File Format | File Format (p.37) | 969 | 968 |
| 20 | JPEG Recorded Pixels and Quality Level/Movie Recorded Pixels | JPEG Recorded Pixels and Quality Level (p.37)/Movie Recorded Pixels (p.37) | 973-976 | 972 |
| 21 | Shake Reduction/Movie SR | Shake Reduction/Movie SR | 985-986 | 984 |
| 22 | AA Filter Simulator | AA Filter Simulator (p.61) | 992 | 991 |
| 23 | Exposure Setting | Exposure Setting (p.40) | 971 | 970 |
| 24 | Recording Sound Level | Recording Sound Level (p.40) | 978-979 | 977 |
| 25 | Playback Sound Volume | Playback Sound Volume | 981 | 980 |
| 26 | Framerate | Framerate (p.37) | 983 | 982 |
| 27 | Current date and time | Current date and time | 988 | 987 |
| 28 | Destination | Destination (p.81) | 990 | 989 |

**m47 比对**：m47 §3.3 的手册原文列 + `MANUAL_PANEL_28` 元组与本表逐项完全一致（28/28 相同，0 不同，顺序也一致；m47 的 `MANUAL_PANEL_28` 可直接用）。

```python
MANUAL_PANEL_28 = (
    "Function name",  # txt 806; 编号@805
    "Setting",  # txt 810; 编号@809
    "Card slot number",  # txt 815; 编号@814
    "Number of recordable still pictures/Movie recordable time",  # txt 817-819; 编号@816
    "ISO AUTO Setting",  # txt 827; 编号@826
    "Highlight Correction",  # txt 829-830; 编号@828
    "Shadow Correction",  # txt 837-838; 编号@836
    "Digital Filter",  # txt 844; 编号@843
    "HDR Capture",  # txt 846; 编号@845
    "Pixel Shift Resolution",  # txt 848-849; 编号@847
    "High-ISO NR",  # txt 808; 编号@807
    "Slow Shutter Speed NR",  # txt 812-813; 编号@811
    "Distortion Correction",  # txt 821-822; 编号@820
    "Peripheral Illumination Correction",  # txt 824-825; 编号@823
    "AF Assist Light",  # txt 832; 编号@831
    "AF Mode/Contrast AF",  # txt 834-835; 编号@833
    "Focusing area (AF point)/Focus Peaking",  # txt 840-842; 编号@839
    "Memory Card Options",  # txt 851-852; 编号@850
    "File Format",  # txt 969; 编号@968
    "JPEG Recorded Pixels and Quality Level/Movie Recorded Pixels",  # txt 973-976; 编号@972
    "Shake Reduction/Movie SR",  # txt 985-986; 编号@984
    "AA Filter Simulator",  # txt 992; 编号@991
    "Exposure Setting",  # txt 971; 编号@970
    "Recording Sound Level",  # txt 978-979; 编号@977
    "Playback Sound Volume",  # txt 981; 编号@980
    "Framerate",  # txt 983; 编号@982
    "Current date and time",  # txt 988; 编号@987
    "Destination",  # txt 990; 编号@989
)
```

## 3. 待核 B：Status Screen 26 项（PDF p.12 / 印刷 p.10）

- 页标题：txt 514 `Monitor Display`；右栏标题 `Status Screen`（txt 556–557）。编号清单 **txt 564–629**（第 1 项号在 564，文本 565；第 26 项文本到 625，后接 626–629 的 12/13 收尾；核对列在 630 以后是图中数字引线）。
- 页图（`p12.png` + 4× 裁剪 `m48_crop_p12_list_{left,right}_{top,bottom}.png`）：左列 1–13、右列 14–26。

| # | golden（去页码） | 原文（txt，含页码；换行/断词已拼回） | txt 文本行 | 编号行 |
|---:|---|---|---:|---:|
| 1 | Exposure Mode | Exposure Mode (p.38) | 565 | 564 |
| 2 | AE Lock | AE Lock | 569 | 568 |
| 3 | Digital Filter/HDR Capture/Pixel Shift Resolution | Digital Filter (p.58)/HDR Capture (p.59)/Pixel Shift Resolution (p.60) | 573-575 | 572 |
| 4 | Wireless LAN status | Wireless LAN status (p.86) | 583-584 | 582 |
| 5 | GPS positioning status | GPS positioning status (p.62) | 589-590 | 588 |
| 6 | Shake Reduction/Horizon Correction | Shake Reduction/Horizon Correction | 595-596 | 594 |
| 7 | Battery level | Battery level | 602 | 601 |
| 8 | E-dial guide | E-dial guide | 607 | 606 |
| 9 | Shutter speed | Shutter speed | 609 | 608 |
| 10 | Aperture value | Aperture value | 613 | 612 |
| 11 | EV Compensation/Exposure Bracketing | EV Compensation (p.39)/Exposure Bracketing (p.50) | 617-619 | 616 |
| 12 | EV bar scale | EV bar scale | 627 | 626 |
| 13 | Sensitivity | Sensitivity (p.41) | 629 | 628 |
| 14 | AE Metering | AE Metering (p.42) | 567 | 566 |
| 15 | Focus Method | Focus Method (p.44) | 571 | 570 |
| 16 | Card slot number | Card slot number | 577 | 576 |
| 17 | File Format | File Format (p.37) | 579 | 578 |
| 18 | Image storage capacity | Image storage capacity | 581 | 580 |
| 19 | Flash Exposure Compensation | Flash Exposure Compensation (p.43) | 586-587 | 585 |
| 20 | White Balance fine-tuning | White Balance fine-tuning (p.55) | 592-593 | 591 |
| 21 | Drive Mode | Drive Mode (p.48) | 598 | 597 |
| 22 | White Balance | White Balance (p.54) | 600 | 599 |
| 23 | Focusing area (AF point) | Focusing area (AF point) (p.45) | 604-605 | 603 |
| 24 | Custom Image | Custom Image (p.56) | 611 | 610 |
| 25 | Flash Mode | Flash Mode (p.43) | 615 | 614 |
| 26 | Operation guide, and number of shots during Multi-exposure, Interval Shooting or Interval Composite | Operation guide, and number of shots during Multi-exposure, Interval Shooting or Interval Composite | 621-625 | 620 |

**m47 比对**：m47 §3.2 的 26 行手册原文与本 golden 完全一致（26/26 相同，0 不同，0 缺）。其建议的 `STATUS_ITEMS[2]`、`STATUS_ITEMS[25]` 两个替换串也与原文一致（均为去页码后）。

```python
MANUAL_STATUS_26 = (
    "Exposure Mode",  # txt 565; 编号@564
    "AE Lock",  # txt 569; 编号@568
    "Digital Filter/HDR Capture/Pixel Shift Resolution",  # txt 573-575; 编号@572
    "Wireless LAN status",  # txt 583-584; 编号@582
    "GPS positioning status",  # txt 589-590; 编号@588
    "Shake Reduction/Horizon Correction",  # txt 595-596; 编号@594
    "Battery level",  # txt 602; 编号@601
    "E-dial guide",  # txt 607; 编号@606
    "Shutter speed",  # txt 609; 编号@608
    "Aperture value",  # txt 613; 编号@612
    "EV Compensation/Exposure Bracketing",  # txt 617-619; 编号@616
    "EV bar scale",  # txt 627; 编号@626
    "Sensitivity",  # txt 629; 编号@628
    "AE Metering",  # txt 567; 编号@566
    "Focus Method",  # txt 571; 编号@570
    "Card slot number",  # txt 577; 编号@576
    "File Format",  # txt 579; 编号@578
    "Image storage capacity",  # txt 581; 编号@580
    "Flash Exposure Compensation",  # txt 586-587; 编号@585
    "White Balance fine-tuning",  # txt 592-593; 编号@591
    "Drive Mode",  # txt 598; 编号@597
    "White Balance",  # txt 600; 编号@599
    "Focusing area (AF point)",  # txt 604-605; 编号@603
    "Custom Image",  # txt 611; 编号@610
    "Flash Mode",  # txt 615; 编号@614
    "Operation guide, and number of shots during Multi-exposure, Interval Shooting or Interval Composite",  # txt 621-625; 编号@620
)
```

## 4. 待核 C：Live View 26 项（PDF p.13 / 印刷 p.11）

- 页标题：txt 687 `Live View`；编号清单 **txt 688–750**。
- 页图（`p13.png` + 4× 裁剪 `m48_crop_p13_list_{left,right}_{top,bottom}.png`）：左列 1–12（+ 13 起在右列）、右列 13–26。

| # | golden（去页码） | 原文（txt，含页码；换行/断词已拼回） | txt 文本行 | 编号行 |
|---:|---|---|---:|---:|
| 1 | Exposure Mode | Exposure Mode (p.38) | 689 | 688 |
| 2 | Flash Mode | Flash Mode (p.43) | 694 | 693 |
| 3 | Drive Mode | Drive Mode (p.48) | 696 | 695 |
| 4 | White Balance | White Balance (p.54) | 701 | 700 |
| 5 | Custom Image | Custom Image (p.56) | 703 | 702 |
| 6 | Digital Filter/HDR Capture/Pixel Shift Resolution | Digital Filter (p.58)/HDR Capture (p.59)/Pixel Shift Resolution (p.60) | 707-709 | 706 |
| 7 | Wireless LAN status | Wireless LAN status (p.86) | 717-718 | 716 |
| 8 | GPS positioning status | GPS positioning status (p.62) | 724-725 | 723 |
| 9 | AE Metering | AE Metering (p.42) | 731 | 730 |
| 10 | Shake Reduction/Horizon Correction/Movie SR | Shake Reduction/Horizon Correction/Movie SR | 735-737 | 734 |
| 11 | Battery level | Battery level | 748 | 747 |
| 12 | Temperature warning | Temperature warning | 750 | 749 |
| 13 | Electronic Level (horizontal tilt) | Electronic Level (horizontal tilt) (p.17) | 691-692 | 690 |
| 14 | Electronic Level (vertical tilt) | Electronic Level (vertical tilt) (p.17) | 698-699 | 697 |
| 15 | Histogram | Histogram | 705 | 704 |
| 16 | EV Compensation | EV Compensation (p.39) | 711 | 710 |
| 17 | EV bar scale | EV bar scale | 713 | 712 |
| 18 | Operation guide | Operation guide | 715 | 714 |
| 19 | AE Lock | AE Lock | 720 | 719 |
| 20 | Shutter speed | Shutter speed | 722 | 721 |
| 21 | Aperture value | Aperture value | 727 | 726 |
| 22 | Sensitivity | Sensitivity (p.41) | 729 | 728 |
| 23 | File Format | File Format | 733 | 732 |
| 24 | Card slot number in use | Card slot number in use | 739 | 738 |
| 25 | Image storage capacity | Image storage capacity | 741 | 740 |
| 26 | Face detection frame (when [Contrast AF] is set to [Face Detection]) | Face detection frame (when [Contrast AF] is set to [Face Detection]) (p.46) | 743-746 | 742 |

**m47 比对**：m47 §2.2 的 26 行字段表与本 golden 完全一致（26/26 相同，0 不同，0 缺）。

```python
LIVEVIEW_26 = (
    "Exposure Mode",  # txt 689; 编号@688
    "Flash Mode",  # txt 694; 编号@693
    "Drive Mode",  # txt 696; 编号@695
    "White Balance",  # txt 701; 编号@700
    "Custom Image",  # txt 703; 编号@702
    "Digital Filter/HDR Capture/Pixel Shift Resolution",  # txt 707-709; 编号@706
    "Wireless LAN status",  # txt 717-718; 编号@716
    "GPS positioning status",  # txt 724-725; 编号@723
    "AE Metering",  # txt 731; 编号@730
    "Shake Reduction/Horizon Correction/Movie SR",  # txt 735-737; 编号@734
    "Battery level",  # txt 748; 编号@747
    "Temperature warning",  # txt 750; 编号@749
    "Electronic Level (horizontal tilt)",  # txt 691-692; 编号@690
    "Electronic Level (vertical tilt)",  # txt 698-699; 编号@697
    "Histogram",  # txt 705; 编号@704
    "EV Compensation",  # txt 711; 编号@710
    "EV bar scale",  # txt 713; 编号@712
    "Operation guide",  # txt 715; 编号@714
    "AE Lock",  # txt 720; 编号@719
    "Shutter speed",  # txt 722; 编号@721
    "Aperture value",  # txt 727; 编号@726
    "Sensitivity",  # txt 729; 编号@728
    "File Format",  # txt 733; 编号@732
    "Card slot number in use",  # txt 739; 编号@738
    "Image storage capacity",  # txt 741; 编号@740
    "Face detection frame (when [Contrast AF] is set to [Face Detection])",  # txt 743-746; 编号@742
)
```

## 5. 待核 D：Shooting Info Display selection 的 4+2 选项标签（PDF p.15 / 印刷 p.13）

- 页标题 `Shooting Info Display`（txt 1004）；说明句 txt 999–1001。两个分组标题：txt 1002 `When shooting with the viewfinder`；txt 1003 `When shooting with Live View`。
- 页图（`p15.png` + 4× `m48_crop_p15_sel_top.png` / `..._bottom.png`）：上块 = When shooting with the viewfinder（前 4 项：Status Screen、Electronic Level、Display Off、Electronic Compass）；下块 = When shooting with Live View（后 2 项：Standard Information Display、No Information Display）。**不是同一屏 6 项，而是 4+2 两套。**
- 4 个取景器选项是拉起顺序（p15 从上到下）；2 个 Live View 选项亦然。

| 分组 | 标签 golden | txt 标签行 | 说明正文行 | 标签所在页图位置 |
|---|---|---:|---:|---|
| When shooting with the viewfinder（1002） | Status Screen | 1005–1006 | 1007–1008 | p15 上块第 1 行 |
| 同上 | Electronic Level | 1009–1010 | 1011–1023 | p15 上块第 2 行 |
| 同上 | Display Off | 1024–1025 | 1026 | p15 上块第 3 行 |
| 同上 | Electronic Compass | 1027–1028 | 1029–1035 | p15 上块第 4 行 |
| When shooting with Live View（1003） | Standard Information Display | 1036–1038 | 1039–1040 | p15 下块第 1 行 |
| 同上 | No Information Display | 1041–1043 | 1044–1045 | p15 下块第 2 行 |

```python
INFO_SELECT_VIEWFINDER = ("Status Screen", "Electronic Level", "Display Off", "Electronic Compass")  # txt 1005-1006, 1009-1010, 1024-1025, 1027-1028
INFO_SELECT_LIVEVIEW = ("Standard Information Display", "No Information Display")  # txt 1036-1038, 1041-1043
```

**m47 比对**：m47 §2.1 的 4 个取景器选项与 2 个 Live View 选项逐字相同（4/4 + 2/2 同，0 不同），分组也一致。

## 6. 与 m47 的逐项比对（差异清单）


| 清单 | m47 位置 | 项数 | 同 | 不同 | 缺/多 |
|---|---|---:|---:|---:|---:|
| Control Panel 28 | §3.3 + `MANUAL_PANEL_28` | 28 | 28 | 0 | 0 |
| Status Screen 26 | §3.2 | 26 | 26 | 0 | 0 |
| Live View 26 | §2.2 | 26 | 26 | 0 | 0 |
| selection 4+2 | §2.1 | 4 + 2 | 4 + 2 | 0 | 0 |
| 页码映射 | §1 | 4 | 4 | 0 | 0 |

**差异清单为空。** 没有需要「纠正 m47 正确文本」的条目。

### 易错字样单点确认（m47 全部写对，与原文一致）

- `Framerate`：p.14 #26，txt 983 — 一个词、大写 F（不是 `Frame rate`）；p.16 回放 Detailed #42 同样是 `Framerate`。
- `High-ISO NR`：p.14 #11，txt 808 — `High-ISO` 用连字符（ASCII U+002D），`NR` 大写。
- `Slow Shutter Speed NR`：p.14 #12，txt 812–813 — 无连字符、`Speed` 小写。
- `Shake Reduction/Movie SR`：p.14 #21，txt 984–986；Live View #10 是 `Shake Reduction/Horizon Correction/Movie SR`（txt 735–737）— 斜杠无空格，`Movie SR` 两词。
- `Focus Peaking`：p.14 #17，txt 840–842 — `Focusing area (AF point)/Focus Peaking`（斜杠前是 `)`）。
- `AE Lock` / `AE Metering`：Status #2（569）/ #14（567）；Live View #19（720）/ #9（731） — 大小写照原文。
- `White Balance fine-tuning`：Status #20，txt 592–593 — 跨行断词 `fine-` + `tuning`，有连字符。
- `E-dial guide`：Status #8，txt 607 — 小写 `d`、连字符。
- `Card slot number`（Status #16，577）vs `Card slot number in use`（Live View #24，739）— 后者多 `in use`，不要混。
- `ISO AUTO Setting`（p.14 #5，827）— 全大写 `AUTO`；`AF Mode/Contrast AF`（p.14 #16，834–835）；`JPEG Recorded Pixels and Quality Level/Movie Recorded Pixels`（p.14 #20，973–976）— `and Quality Level` 在斜杠前。
- `Electronic Level (horizontal tilt)`（Live View #13，691–692）与 `Electronic Level (vertical tilt)`（#14，698–699）— `tilt` 小写，`horizontal` 在前。
- `Operation guide, and number of shots during Multi-exposure, Interval Shooting or Interval Composite`（Status #26，621–625）— 有逗号、`or`（不是 `and`）；不能只取 `Operation guide`。
- `Number of recordable still pictures/Movie recordable time`（p.14 #4，817–819）、`Peripheral Illumination Correction`（824–825）、`AA Filter Simulator`（992）、`Destination`（990）、`Current date and time`（988）。
- selection 标签：`Status Screen` / `Electronic Level` / `Display Off` / `Electronic Compass`；`Standard Information Display` / `No Information Display` — 均为标题大小写，`Display Off` 两词。
- 全部 80 条 golden 为纯 ASCII；三个连字符词（`E-dial guide`、`White Balance fine-tuning`、`High-ISO NR` 以及长 `Multi-exposure` 串）的连字符是 ASCII U+002D。

### 一条非转写层面的措辞（不影响清单/结论）

- m47 §2.1 说 p.15 把 6 个选项按「取景器 / Live View」两状态「分栏」。页图实际是**上下两块表**（上：When shooting with the viewfinder；下：When shooting with Live View），不是左右分栏。只影响版式描述用词；4+2 分组、标签、页码均正确。

## 7. 复现 / 临时产物（均在 `_analysis/refs/`，.gitignore 已忽略，未入库）

- 脚本：`m48_pdftext_tmp.py`（PDF p12–15 文本抽取）、`m48_blocks_tmp.py` / `m48_blocks2_tmp.py`（text block+bbox）、`m48_pdfmeta_tmp.py`（页数/页标签/TOC）、`m48_crops_tmp.py`（4× clip 裁剪）。
- 裁剪：`m48_crop_p12_list_*.png`、`m48_crop_p13_list_*.png`、`m48_crop_p14_list_*.png`、`m48_crop_p15_sel_{top,bottom}.png`（共 14 张）。
- 复现要点：`py _analysis/refs/m48_pdftext_tmp.py`（需 `PYTHONIOENCODING=utf-8`，否则 Windows GBK console 会报 UnicodeEncodeError；不影响分析）。
- 未运行：pytest / check_all / run_ui（遵守只读、不干扰 root 正在改代码的约束）。未改 k3ii/、tests/、docs/ 或其它 `_analysis` 文件。

## 8. 诚实边界

- 本复核只覆盖「字段标签清单 / 选择项标签 / 页码映射」及其顺序；未评审 m47 的版式分析、示例值、代码对照结论。
- p.14 三个模式面板（A 模式 / When shooting with Live View / C mode）的 1–28 字段总表是同一套编号（页图可见 3 套示意画面复用编号；具体可选性见 txt 797–798）。本报告仅核 28 项姓名与顺序，不声称每种模式都能选 28 项。
- golden 是「去页码」规范化串，不是含 `(p.N)` 的逐字原文；若测试要锁定逐字原文，请带 §2–§5「原文」列，而不是 golden。

