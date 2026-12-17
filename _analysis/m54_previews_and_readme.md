# m54：路线 A 四屏预览图重生成 + README §0.5.2 文档（2026-12-17 03:3x 本机）

> 背景：m45 时入库的 `docs/images/k3ii-realscreen-status.png` / `-panel.png` 是 m45 的旧渲染（旧 panel 字段表错、旧 status 有重复电池、旧 caption 口径）。m48–m53 已改数据/版式/新增两屏，但图片仍是旧的。
> 本轮 v18.0 交付物同步（非 G 门禁项）。

## 1. 做了什么

- 新增 `_analysis/m54_refresh_realscreen_previews.py`：从 `k3ii/ui/realscreen.py` 的 `render_*` 现算，重写/新增：
  - `docs/images/k3ii-realscreen-status.png`（18,338 B；m53 状态屏）
  - `docs/images/k3ii-realscreen-panel.png`（21,924 B；m52 折行后的 28 项索引格）
  - `docs/images/k3ii-realscreen-select.png`（17,471 B；m49 第三屏）
  - `docs/images/k3ii-realscreen-liveview.png`（16,542 B；m50 Live View 占位+HUD）
  - `docs/images/k3ii-realscreen-four.png`（984×740；2×2 合图，标注各页名 + 「host-drawn schematic … not firmware pixels」脚注）
  - 首版合图标签过长在下方重叠 → 改为每格短标题 + 底部统一脚注后重生成（已目视）。
- `README.md` 新增 **§0.5.2 真机显示（路线 A：`--realscreen`）**：四屏表（手册页 印刷/PDF、内容、进入方式）、键条说明（DISP 三态 + LIVE 宿主演示键）、实点/打磨摘要、诚实边界（宿主绘制/手册示例/非固件像素/非真机截图/Live View 占位）、四屏合图与单图、报告指针。
- `README.md` 顶部 12-17 行补 m54 一句；入口文档 12-17 段补 m54 一句。
- `_analysis/m45_realscreen_and_clicks.md` 追加「§6 追记（m48–m54）」：说明旧图/旧描述是 m45 时点；新图已重生成。

## 2. 验证

- 生成脚本运行：5 个 png 写出；合图 984×740 目视（四页清晰、无重叠；脚注完整）。
- `README.md` 新节内相对链接/图片路径存在（`docs/images/k3ii-realscreen-four.png` 等）；`consistency_check` 仍一致（518）；`m41_doc_audit` 162/162/0。
- 文档改动未影响代码/测试（518 collected 不变）。

## 3. 边界

- 图都是**宿主 PIL 绘制示意**（手册版式近似 / 手册示例值）；不是固件像素、不是真机截图；Live View 画面为占位。
- `docs/images` 的旧图被覆盖是预期（它们是「当前交付预览」）；历史 m45 版式只在报告文字与 git 历史里保留。
- （m59 追记：Status 图标补齐后再次重生成；sha status `efca484d9370` / select `714bd8c72b58` / four `15e94501457e` / panel、liveview 不变；见 `m59_status_icons.md`。）
