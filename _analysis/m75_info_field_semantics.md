# m75：审计遗留低风险 API 语义清理（v21.0，2026-12-18 19:06–19:10 本机）

> 依据：独立审计 §4.5 / 对照复核 §5、v20 审计 R4/README。低风险、不增 test。

## 改动

- `k3ii/ui/realscreen.py`：`page=='pb_select'` 的 `info` 新增 **`host_demo_only: True`**；保留历史字段 `select_implemented: True` 作兼容，但代码注释明写“仅宿主 4WL/4WR/4WOK 演示，不是固件 C/D/E 选择”。Shooting Info Display selection（`page=='select'`）仍是 `select_implemented=False` 且**无** `host_demo_only`。
- `fields_drawn` 处加注释：它是 `DETAILED_*_IDS` 清单长度（manifest），不是逐次渲染调用计数；逐调用/像素/文字守卫见 tests 与报告。
- `tests/test_ui_realscreen.py`：`test_playback_captions_sources_and_info` 增 `host_demo_only is True`；`test_disp_cycles_status_panel_and_info_select` 增 `host_demo_only not in info`（select 页）。
- 未改名 `select_implemented`（兼容旧脚本/测试）；未改 `fields_drawn` 值。旧 docstring（run_ui/realscreen）在 m73 已清；不再有 `Detailed stub`/`系统 Python 3.13 已损坏`/`真机显示` 措辞（git grep 0 命中）。

## 验证

- `pytest tests/test_ui_realscreen.py -q -o addopts=` → **28 passed in 1.95 s**；collect 仍 **533**（源 def 519），无字体仍 25 passed,3 skipped（未跑但只改 info 字段，不涉字体）。
- 下一步：AV 调查报告（av-investigator）+ Routea LiveView/C 设计审查。
