
---

## 8. 进度记录

### 8.1 A1 + A2 已完成（2026-12-09 00:40）

| 任务 | 产物 | 状态 |
|---|---|---|
| A1 | `k3ii/ui/layout.py`（`clamp` / `integer_scale` / `fit_inside` / `grid_rects` / `format_status`） | ✅ 纯函数，无 Tk 依赖 |
| A1 测试 | `tests/test_ui_layout.py`（9 项） | ✅ 覆盖比例、不放大、非法源、栅格边界与不重叠、状态格式化 |
| A2 | `k3ii/ui/session.py`（`EmulatorSession`：工作线程 + 命令队列 + `describe`） | ✅ UI 线程只投递命令，机器只在 `k3ii-session` 线程里动 |
| A2 测试 | `tests/test_ui_session.py`（9 项，用假机器） | ✅ 覆盖 boot/run/state/call、异常回传、关闭后拒绝、缺文件报错 |

**真实机器冒烟（实测）**：

```
boot('checkpoint')  1.4 s   ins=1,140,200,000 ticks=11,401 devices=37 console='Root\r\n'
state() 与 boot 一致 True
run(100k)           ins +100,000
线程名               'k3ii-session'
```

⇒ **A 阶段的底座（布局 + 会话）已可用，且快照恢复只要 1.4 s**，比原估计更适合做交互式界面。

### 8.2 下一步（A3–A6）

| # | 任务 | 说明 |
|---|---|---|
| A3 | `input.py` | 虚拟按键 → `k3ii/host/keypad.py` 折叠链路（在会话线程里执行） |
| A4 | `screen.py` | 抓帧 → PNG → Tk `PhotoImage`；无检查点时降级 StatePanel |
| A5 | `app.py` | 窗口：画布 + 按键区 + 状态栏（用 A1 的 `grid_rects`） |
| A6 | `run_ui.py` + README | 一条命令可用 |
