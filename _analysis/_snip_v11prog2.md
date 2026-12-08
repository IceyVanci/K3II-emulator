
### 8.3 A3 + A4 已完成（2026-12-09 01:20）

| 任务 | 产物 | 状态 |
|---|---|---|
| A3 | `k3ii/ui/input.py`：`InputBridge`（press / release_all / status / fold / tap / ensure_clean） | ✅ 全部走 `session.call`，UI 线程不碰 Cpu |
| A3 测试 | `tests/test_ui_input.py`（11 项） | ✅ 极性、脏标记与恢复、未知键报错、折叠解码 |
| A4 | `k3ii/ui/screen.py`：`FirmwareFrameSource` / `StatePanelSource` / `make_default_source` | ✅ 拿不到固件帧就降级为**真实状态面板**并写明「固件尚未绘制」 |
| A4 测试 | `tests/test_ui_screen.py`（7 项） | ✅ 图片分支、降级分支、探针缓存、按检查点选择 |

**真实机器冒烟（实测）**：

```
tap(KEY91, mode=2)     down_bit=0  up_bit=1   dirty=True     # 折叠输出随按键翻转
ensure_clean()        recovered=True          1.39 s         # 用检查点恢复干净状态
capture()             kind=image  0.67 s     8192x256       # 固件自己上传的一帧
```

### 8.4 新发现：折叠是「破坏性」操作（必须记录）

`KeyPad.collapse()` 会跑固件自己的 `CSwitchService`；跑完之后**调度器不再派发任务**：

| 观测 | 结果 |
|---|---|
| 折叠后再投递显示事件 | TCB 里显示任务确实从 `waiting(2)` 变 `ready(1)`，但**永远不被调度** |
| 再跑 40 万条 | `pump 0x024F4ABC` 命中 **0**（不折叠时命中 1） |
| 只构造 KeyPad / 只 press | 不影响（pump 仍命中 1） |
| 折叠后机器还能跑 | 能（ins/ticks 正常推进，PC 在空闲循环） → 是**调度问题**而非死机 |

**已采取的对策**：`InputBridge` 维护 `dirty` 标记；`ensure_clean()` 在**抓帧前**用检查点重开一次（1.39 s），
这样多次按键只付一次恢复代价。根因（调度器为何停摆）尚未查明，已作为遗留问题记录。
