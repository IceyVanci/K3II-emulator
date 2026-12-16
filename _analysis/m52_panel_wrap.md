# m52：打磨1 —— Control Panel 索引格不再截短字段名（完整 28 项原文折行显示）（2026-12-17 03:2x 本机）

> 触发：m49 报告 §2 末已记「panel 长名仍按旧逻辑截短带 "." —— 属显示打磨项，数据已为原文」；m50 预览复核再次看到。m48 把 `PANEL_ITEMS` 换成手册 28 项原文后，旧 `render_panel` 仍按 `name[:19] + "."` 截短显示，画面与「完整原文」不一致。
> 本轮 v18.0 打磨（非 G 门禁项）。

## 0. 一句话

新增 `wrap_label(name, width=23)` 折行函数并在 `render_panel` 用它：**28 项字段名完整显示（≤3 行 × ≤23 字符，7px，垂直居中），不再截短**；去掉旧 8px 两行截断与 `--` 占位小字。测试加 1 条（该文件 11→12；总收集 **516 → 517**）。新 panel 预览 `_analysis/refs/m52_panel_preview.png` 已目视：最长 #4（Number of recordable still pictures/Movie recordable time）与 #20（JPEG Recorded Pixels and Quality Level/Movie Recorded Pixels）分 3 行完整可读。

## 1. 代码改动（k3ii/ui/realscreen.py）

- 新增纯函数 `wrap_label(name, width=23)`：
  - 按空格优先折行；单个词超长约硬折；返回行列表（不改字）。
  - 性质（测试）：`"".join(lines).replace(" ", "") == name.replace(" ", "")`，每行 ≤23 字符，28 项均 ≤3 行。
- `render_panel`：
  - `_text(number, 7, DIM)`；`lines = wrap_label(name, 23)`；`y_start = y + max(2, (cell_h - 8 * len(lines)) // 2)` → 逐行 `_text((x+13, y_start+li*8), ln, 7, TEXT)`。
  - 删除旧逻辑 `label = name if len<=20 else name[:19] + "."` 及旧两行换行、删除每格底部的 `--`。
- 未改其它页面渲染（status/select/liveview 的 sha 保持：`status 91178efa570e` / `select fba7143d9781` / `liveview 09a3a2392a17`）；**panel 的 sha 由 `19ac27d0f0ae` → `1b3f115698f8`**（m51 报告里的旧 panel sha 是 m52 前的事实；若重跑 m51 探针，panel 期望值自动从渲染取，无需改探针）。

## 2. 测试

`tests/test_ui_realscreen.py` 新增 `test_wrap_label_keeps_full_manual_names_within_cell`：
- 28 项原文全部：1–3 行、每行 ≤23 字符、非空格字符零丢失；
- 最长两项（#4/#20）确实 ≥2 行（证明是折行不是截断）。
- 该文件 11→12 条；总收集 **516 → 517**。

## 3. 实测

- `pytest tests/test_ui_realscreen.py -q -o addopts=` → **12 passed**（0.24 s）。
- 预览 `_analysis/refs/m52_panel_preview.png`（480×320，gitignored）目视：28 格完整显示；#4 / #20 三行，其余 ≤2 行。
- `pytest --collect-only` → 517；`check_all --fast` / consistency 见提交前复测。
- 说明：仍只是宿主「字段索引格」（4×7 等格；非手册面板版式）—— 与 m48 口径一致，未改 caption。

## 4. 边界 / 后续可选打磨

- （m56 注：liveview sha 后由 `09a3a2392a17` 变 `c17401466729`（竖线右移），本报告 sha 是 m52 时点；m56 另加字体回退像素守护，本机 Arial 下像素不变。）
- 只是显示层折行；字段名仍是手册原文（table-verifier 28/28 复核过）。
- 手册 Control Panel 是 3 套模式面板的非等格版式（m47 §3.4）；本轮仍不做重排（拉伸项）。
- Status 画面缺的若干图形字段（m47 §3.4）仍未补；留作可选。
