# m71（A7）：TkApp 按键分发接线测试（2026-12-18 04:36–04:38 本机）

> 触发：独立审计 §5.2/§5.1（接线测试只是源码子串；没有 TkApp `_press_key`→`tap_matrix`/`_on_tap`→`handle_key` 集成测试）。计划 v20 A7。

## 做了什么

- 在现有 `tests/test_ui_realscreen.py::test_run_ui_wires_real_key_order_for_realscreen` 末尾追加（不新增 test → 仍 532）：`TkApp.__new__` + 假 bridge/screen，`_submit` 同步存下 (fn,on_done) 再手动执行。
- 断言：
  1. `LIVE/4WL/4WR/4WOK` → 只走 `bridge.tap_matrix`；callback `_on_matrix_tap` 才 `screen.handle_key`；未调用 `bridge.tap`。
  2. `S1/KEY91` → `bridge.tap(name, mode)` 且等于 `DIRECT_KEY_MODES`（S1→3、KEY91→2）；`screen.handle_key` 收尾。
  3. `AF/S2/KEY8F/KEY90/PLAY` → 不 submit、不碰 bridge，只 `screen.handle_key`（`_on_direct_without_fold`）。
  4. `_on_matrix_tap`：缺 press 或缺 release 时 `handle_key` 不调用（空 keys）；两个都有才调用。

## 结果 / 边界

- `pytest tests/test_ui_realscreen.py -q -o addopts=` → **27 passed in 1.66 s**；`--collect-only` 仍 532。
- 这是**无 Tk 的接线逻辑测试**（stub bridge/screen）；真实 Tk 鼠标路径见 m68（Win32 守卫 + CUA 截图）。不证明固件采样值，只证明分发规则与门控（press_ok and release_ok）。
