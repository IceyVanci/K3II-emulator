# m76 附：v21 e67 soak（HEAD a8c0c18，536 tests）3/3 干净 + m76 全量终检（2026-12-18 19:24–19:56 本机）

> `_analysis/soak/e67/soak_result.json`；`_analysis/m76_gate_full_536.txt`。

## 1. e67 soak（19:32:44–19:56:02，HEAD a8c0c18，m76 三变体）

- 3/3 ok，exit 0×3；每 run **536 passed**；durations（summary）504.00 / 490.80 / 400.09 s（进程 dur 504.88 / 491.66 / 400.80；mean 465.78，median 491.66，total 1397.34 s）；**AV 148 行/run**（stderr 661,798 B）；`source_dirty_runs []`、heads [a8c0c18]。
- 启动 19:32:44，结束 19:56:02；期间无 tracked 写入（工作树只有 untracked `_analysis/av21/` 与报告；soak `source_dirty` 只按 tracked/soak 目录计算，仍 false）。
- 噪声慢于早先 e65/e66（400–505 s/run；系统当时负载/AV 调查收尾并行）；pytest 摘要与 536 计数稳定。

## 2. m76 全量 gate（19:24–19:32，HEAD a8c0c18）

- `_analysis/m76_gate_full_536.txt`：`pytest 全量 491.7s` / **536 passed, 1 warning in 490.90s (0:08:10)** / **AV 噪声 148 行** / verify_all 26.1 s / verify_lv 13.7 s / consistency 0.7 s / `四项检查：全部通过，总耗时 532.2 秒`；exit 0。
- 该轮与 av-investigator 收尾部分重叠（AV 报告 19:27 完成），所以耗时接近 e67 run1/2；不是失败。

## 3. 其他验证（19:56–19:58）

- `verify_evening` → exit 0，16 OK / 0 FAIL（`_analysis/m76_verify_evening.txt`）；`run_ui.py --selfcheck` → 自检结果全部通过（4 源）；`run_demo.py --fast` → exit 0。
- doc audit 162/162/0、consistency 一致（收口后复跑见 closure）。

## 4. 结论

- v21 代码 HEAD a8c0c18：全量 536 passed / 0 skipped；e67 3/3；AV 148 为已知基线（根因见 `_analysis/m74_av_noise_investigation.md`）。
- 旧 e64/e65/e66 仍为 v20（532/533）证据；v21 起 536 的稳定性由 e67 覆盖。
