
### 8.5 A5 + A6 已完成（2026-12-09 01:40）—— **里程碑 M12 达成**

| 任务 | 产物 | 状态 |
|---|---|---|
| A5 | `k3ii/ui/app.py`：`TkApp`（屏幕画布 + 按键画布 + 状态栏 + 抓帧/恢复按钮 + 常驻 worker 队列） | ✅ |
| A6 | `run_ui.py`（`--cold` / `--no-capture` / `--screen-scale`）+ README §0.5 | ✅ |
| 布局增强 | `layout.subsample_factor`（Tk 整数抽样）+ `layout.hit_test`（画布命中测试） | ✅ 各带单测 |

**窗口冒烟（实测，不进入 mainloop，手动泵事件）**：

```
轮询状态栏  boot=checkpoint  ins=1140200000  ticks=11401  frames=0  keys=clean
抓帧后      frames=1  图片已加载=True（0.7 s）
按键 KEY91  keys=dirty  dirty=True
```

### 8.6 过程中修掉的两个真实缺陷（都在 app.py 的线程模型里）

| 缺陷 | 现象 | 修法 |
|---|---|---|
| 「忙就丢弃」 | 状态轮询占住 worker，点「抓一帧」被丢弃，界面永远显示「忙…」 | 改成**命令队列**：用户动作排队，不丢 |
| 从 worker 里调 `root.after` | 回调根本没执行，界面永远停在「启动中…」 | 改成**结果队列 + 主线程 `_drain`**（每 30 ms），worker 绝不碰 Tk |

> 这两个都是跨线程 GUI 的经典坑，已写进模块注释，避免以后重犯。

### 8.7 M12 达成判据核对

| 判据 | 结果 |
|---|---|
| 一条命令开窗 | ✅ `python run_ui.py` |
| 按键触发固件折叠输出 | ✅ 状态栏 `keys=dirty`，`tap` 返回 down/up 位 |
| 屏幕区显示固件帧（或明确标注的降级） | ✅ `frames=1` 图片上屏；无检查点时显示状态面板并标注 |
