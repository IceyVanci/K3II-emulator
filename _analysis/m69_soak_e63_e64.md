# m69：soak e63（弃）→ e64 干净 3/3（最终代码 75019c2）（2026-12-18 03:39–04:20 本机）

> 计划 v20.0 A5；独立审计 §5.3（AV 噪声 148/run）。
> 结论：**e64（HEAD 75019c2）3/3 ok、每次 532 passed、0 skipped、exit 0；AV 噪声 148/run 仍在；source_dirty_runs []**。e63 因自己补测 rundown 时开窗产生 debug.log，run3 被标 source_dirty → 不作干净证据、已移 refs。

## 1. e63（已弃，2026-12-18 03:39:55–03:58:13）

- 标签 e63-v20-final；HEAD b536c6d；3 runs：532 passed（363.17 / 359.77 / 372.98 s summary；duration 363.96/360.54/373.74），AV 148/run，exit 0/3。
- **source_dirty_runs = [3]**：run3 的 `git.untracked_other_end = ['debug.log']`（同时 untracked_analysis = [m68_click_log2.md, m68_run_ui2.log, review_v20_diff.md]）。原因：03:54 为补 m68 实点重开 run_ui，windows IME debug.log 落在根目录 → `untracked_other` → source_dirty_end=true；tracked 文件 0 改动。
- 判定：**不作为干净 soak**；`_analysis/soak/e63` → `_analysis/refs/soak_e63_dirty_run3/`（gitignored 存档）。不修改 ledger。

## 2. e64（最终，2026-12-18 04:02:23–04:20:20）

- 启动时：HEAD **75019c2**（m66–m70 后，git clean）；04:02:23 起跑，期间无 tracked 写入、未开 UI。
- ledger：`state=finished`，runs_completed 3，statuses ok×3，exit_codes 0×3，crashes/failures/timeouts 0，tests [532,532,532]（每 run `532 passed`，无 skipped），heads [75019c2]，**source_dirty_runs []**。
- 每次 summary：`532 passed in 365.30s (0:06:05)` / `354.93s (0:05:54)` / `354.32s (0:05:54)`；duration 366.08 / 355.71 / 355.10 s；mean 358.96 s median 355.71 s total 1076.89 s。
- 每 run 的 `av_noise_lines=148`、`stderr_bytes=661,798`（与 e60/e61 同；e62 run1 124 条）。`check_all` 全量 gate（m67）独立打印 AV 148 行。
- 证据：`_analysis/soak/e64/soak_result.json`（入 git）；`run_01..03.*.log` gitignored；控制台 `_analysis/m69_soak_e64.out.txt`。

## 3. AV 噪声结论（未解决）

- 每次全量 148 条 `Windows fatal exception: access violation`（unicorn `mem_map` first-chance；栈顶 cpu.py:102/snapshot.restore 等）仍存在；exit 0、532 passed、无 crash。
- 根因仍未定位；不要把“3/3 exit 0”读成“日志干净”；审计 R1/§6-9/§0-7 已如实写。

## 4. 复跑命令

```powershell
$env:PYTHONPATH='F:\gfx100s-emulator\pentax\_analysis\sandbox_shim'
$env:TEMP='F:\gfx100s-emulator\pentax\_analysis\refs\pytest_tmp_gate'; $env:TMP=$env:TEMP
& $PY -u _analysis/soak/soak_pytest.py --runs 3 --out _analysis/soak/e64 --label e64-v20-final
```
