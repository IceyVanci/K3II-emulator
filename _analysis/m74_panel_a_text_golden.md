# m74：A 模式证据加固——31 次文字逐字段归属 + bbox 适框 golden（v21.0，2026-12-18 18:43–18:49 本机）

> 起点：v20.0 收口 HEAD 513a84f（533 passed）。v20 m73 review S-1 残余：`test_panel_a_mode_layout_and_ink_guards` 无文字 bbox/逐字段归属 golden。新 goal v21.0 active。

## 改动（仅测试；测试数仍 533）

- `tests/test_ui_realscreen.py`：新增 `PANEL_A_TEXT_GOLDEN`（31 条）——每条 `(field_id, 文字, (x,y), size, 色调, anchor)`；把 `_spy` 改为结构化记录 `{xy,s,size,fill,anchor,bbox}`，其中 `bbox = d.textbbox(xy, s, font=_font(size), anchor=anchor)`。
- 断言：`len(_seen) == len(PANEL_A_TEXT_GOLDEN) == 31`；每条按顺序验证字段归属/文字/坐标/字号/颜色(TEXT/DIM)/锚点；`bbox` 必须落在 `PANEL_A_FIELD_RECTS[field_id]` 内（`x0<=bx0<bx1<=x1 and y0<=by0<by1<=y1`）；有文字的字段集 = `PANEL_A_IDS-{17,28}`（17 靶框/28 箭头仅图形）。
- 保留值文字否定断言（拒 200-6400/AF.C/RAW）、整图 PNG sha256[:12]=`e0759a4e8bcd` golden、24 rect/ink/边框/高亮断言。`im` 一次渲染后即恢复 `_text`，确定性复渲染不污染捕获。
- 这样把 #16/#17 放错格、文字超出自身格、把 JPEG→RAW 或 100-3200→200-6400 或 AF.S→AF.C 都会红；已是文字/归属/bbox 的独立 golden（不是 OCR；不是语义证明）。

## 验证

- 正常字体：`pytest tests/test_ui_realscreen.py -q -o addopts=` → **28 passed in 1.99 s**。
- 无字体（WINDIR 无效）：**25 passed, 3 skipped**（wrap/A/status ink 均 skip；与 m73 记录一致）。
- `pytest --collect-only` → **533**（源 def 519；本改动不增 test → 文档计数不变）。
- 调用/bbox 实测（探针输出）：31 次文字全部在各自 rect 内；如 #1 (16,12,179,30)⊂(14,6,310,30)、#5 100-3200 (60,75,174,95)⊂(10,64,284,106)、#16 AF.S (302,179,340,191)⊂(289,162,377,210)、#27 date (16,271,216,286)⊂(10,266,377,304)。

## 边界

- bbox 取当前 Windows 字体（Arial Bold/Segoe UI Bold/Arial 回退链）实测；无 Windows 字体时整条 skip，不假装验证。
- 不证明图标语义/值真值（仍是手册页图读图+近似）；仅证明代码绘制调用逐字段/坐标/适框与本文本清单一致。
