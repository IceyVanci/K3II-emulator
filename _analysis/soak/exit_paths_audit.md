# 退出路径审计（E49 后续；2026-12-15）

> 背景：E49 定位了「`uc_close` × 仍在 `emu_start` 的 `k3ii-session` 线程」→ `0xC0000005`；修复 = 停止标志 + 分片 + `os._exit` 兜底 + atexit 守卫。
> 本审计核查**所有长生命周期会话/引擎使用点**是否都在受控时机关闭。R2 子代理的审计结果因 03:05 会话异常终止未落盘；
> 本节由 root 在恢复阶段（2026-12-15 16:2x）按代码现状静态复核（`k3ii/ui/session.py`、`k3ii/ui/app.py`、`run_ui.py`、`tests/`、`_analysis/`）。

## 1. 机制现状（代码核对）

| 组件 | 事实 |
|---|---|
| `EmulatorSession.close(timeout=5.0)`（session.py:159–171） | 置 `_closed`、`_stop.set()`、投 `None`、`join(timeout)`；记录 `thread_alive_after_close = is_alive()` |
| `_run_worker`（session.py:242–253） | 按 `RUN_CHUNK = 100_000` 分片；每片开头检查 `_stop`；命中即返回 → 线程可 join |
| atexit 守卫（session.py:40–46） | `_LIVE`（WeakSet）里所有活会话在解释器退出时 `close(timeout=1.0)`；线程 target 持 self 引用，故活线程的会话不会被 GC 掉 |
| `run_ui._close_session`（run_ui.py:186–200） | `session.close()`；若 `thread_alive_after_close` → flush + **`os._exit(0)`**（跳过 finalize/uc_close） |
| `app.close()`（app.py:571–586） | 投 (None,None) 结束 UI 轮询、`session.close()`、`root.destroy()`；**不直接**检查 `thread_alive_after_close` |
| 分片耗时 | 真实 Cpu 单次 10 万条约 0.1–0.3 s（历史实测口径）；默认 5 s join 余量约 15–50 个分片 |

## 2. 使用点核查

| 位置 | 用法 | close+join | 兜底 | 判定 |
|---|---|---|---|---|
| `run_ui.py` 的 --selfcheck / --camera / --auto / --screenshot / --fwtext 等路径 | 每处 `try/finally` 调 `_close_session(session)` | ✅ | 线程未停 → `os._exit(0)` | ✅ 覆盖 |
| `run_ui.py` 起窗口路径（约 180–183 行） | `try: ... finally: app.close(); _close_session(session)` | ✅ | `app.close()` 后仍走 `_close_session`（含 `os._exit`） | ✅ 覆盖 |
| `k3ii/ui/app.py` `close()` | 单独调用时只 `session.close()` | ✅（5 s 内正常 join） | 无 `os._exit`；依赖 atexit 守卫（1 s） | ⚠️ 残余风险仅限「单次 `advance` 卡 >6 s」或「不经 run_ui 单独用 app」，**未观测到**；建议可选加固（见 §4） |
| `k3ii/ui/session.py` 自身 | 停止标志 + 分片 + `thread_alive_after_close` | ✅ | atexit 守卫 | ✅ |
| `tests/test_ui_session.py`（唯一用线程的测试） | `FakeMachine`（无 Uc）；每个用例 `finally: s.close()`；`hot-runner` 线程 `join`；E49 三项测试验证 close/atexit | ✅ | — | ✅ 无 Uc 竞态 |
| 其它 tests | 单线程、构造 `Cpu`/`Uc` 后顺序执行；crashhunt 采样 6,380 次退出 + 21,025 次进程内构造/销毁 0 崩 | — | — | ✅ 未见竞态 |
| `_analysis/_dump_canvas.py` | 末尾 `session.close()` | ✅ | — | ✅ |
| `_analysis/verify_evening.py` 第 7 步（E49 子进程） | `s.close(timeout=1.0)` + 打印 `thread_alive_after_close`；exit 0 | ✅ | — | ✅ |
| `_analysis/crashhunt/probe_*.py` | 刻意 `close(timeout=0.001/0.01)` 复现旧缺陷 | 故意不 join | — | 仅取证脚本；**会按设计崩 0xC0000005**，不属生产路径 |
| `SecondCore` / `dualcore` | 第二个 `Uc` 在**同一线程**里创建/使用（第二核探测/演示均同步调用） | 不涉及跨线程 | — | ✅ 当前无线程竞争；将来若「双核 + 后台线程」需套用同一规则 |

## 3. 结论

1. 生产路径（`run_ui.py` 全部模式、`--selfcheck`、窗口关闭）都已覆盖：`session.close()` + 线程未停则 `os._exit(0)` + atexit 守卫。
2. `app.close()` 本身不 `os._exit`，但现有唯一入口 `run_ui.py` 在 `finally` 里紧接着调 `_close_session`；单独复用 `app` 时还有 atexit 守卫。
3. 套件侧 2/24 的触发链仍无证据（tests 无活线程 + Uc 组合）；与 crashhunt 结论一致。

## 4. 可选加固（**2026-12-16 02:15 已实施 1 项 · E57**）

- ✅ **已实施**：`hard_exit_if_thread_alive(session)`（`k3ii/ui/session.py`，从 `run_ui._close_session` 提出）——`thread_alive_after_close` → flush + `os._exit(0)`；`run_ui._close_session` 与 **`TkApp.close()`** 共用（窗口关闭 `WM_DELETE_WINDOW` 也走 close）。`tests/test_exit_hardening.py` 5 条（→ 490 收集）：线程停 → False；线程活 → `os._exit(0)`；`app.close()` 走同一 helper、线程停时照旧 destroy、幂等；run_ui 静态接线。
- 未做（不必要）：`Session.close(hard_exit=)` 参数（helper 已统一）；若后续把 `SecondCore` 放进后台线程，沿用 `session` 的停止标志 + 分片 + join 模式。
