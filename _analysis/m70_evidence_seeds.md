# m70：Status 26 项逐项 ink 守卫 + 字体 fallback 显式 skip（2026-12-18 04:00–04:04 本机）

> 触发：12-18 diff-reviewer `_analysis/review_v20_diff.md` N-1（字体 fallback 静默 PASS）；独立审计 §5.2“26/26 空黑名单自证” / #21 守卫偏窄。计划 v20 A7（证据补强）。

## 1. Status 26 项逐项 ink 守卫（改现有 test，不增 test 数）

- 在 `tests/test_ui_realscreen.py::test_status_icons_are_actually_drawn` 中加 `STATUS_INK_GUARDS`（26 个 `(box, floor)`）；`ink` = `max(R,G,B) >= 60` 的像素数（排除 BG/PANEL/暗底）。
- 实测 ink / floor（floor 约为实测 30–49%；reviewer recheck 后更正）：
  1 226/100 · 2 69/30 · 3 156/70 · 4 91/40 · 5 124/50 · 6 93/40 · 7 224/90 · 8 70/25 · 9 1427/500 · 10 884/300 · 11 119/40 · 12 238/80 · 13 1641/500 · 14 310/100 · 15 423/150 · 16 41/20 · 17 472/150 · 18 494/150 · 19 171/60 · 20 239/80 · 21 197/80 · 22 200/80 · 23 161/60 · 24 746/250 · 25 254/80 · 26 81/30。
- 另把 #21 的完整徽章框 `(338,160,385,186)` 加进来（**新 ink 口径实测 197**，floor 80；旧 `nonbg` 291 是不同口径——不能混；原只有顶条 32>=20）；#24 等旧 4 条 pixel guard 保留。
- 性质：这是**区域级粗证**（该框有亮像素，删图元/文字会掉到 floor 下）；**不是语义/逐像素证明**，也不是 OCR。语义边界照旧（#3 剪影不确定、#14/#23 按可见内容）。
- `tests/test_ui_realscreen.py` 27 passed（1.67 s）；pytest collect 仍 **532**（只扩展现有 test，未新增）。

## 2. 字体 fallback：从静默跳过改 `pytest.skip`（review N-1）

- 改 `test_wrap_label_keeps_full_manual_names_within_cell`：若 `_font(7).path` 不是 str（Pillow 12 fallback 是 BytesIO）→ `pytest.skip("无 Windows 字体（fallback）；Control Panel 100px 版式未验证")`；否则 100px 断言。
- 实测（m70 时点，27 条）：WINDIR 无字体 → **26 passed, 1 skipped**；正常 → **27 passed**。不再显示 27 passed 的“假安静”。
- **m73 后记**：realscreen 28 条；A 版式 test 与 status ink test 也加 fallback skip → 无字体 **25 passed, 3 skipped**（wrap / A 版式 / status ink）；正常 **28 passed**。

## 3. 验证与提交

- 聚焦：`tests/test_ui_realscreen.py` 正常 27 passed；`--fast` 待本轮复核（见记录）。
- 关联：review `N-1`；审计 §5.2；`_analysis/review_v20_diff.md`。
- 未改：render 代码/状态机/测试数。
