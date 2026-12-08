
---

## M8（2026-12-08 19:50–20:10）交付化：把「上电 + 出帧」做成一条命令

### 新增
* `k3ii/host/display_bringup.py`：`DisplayBringup`，把 M6 的实验固化成模块 API
  （`bring_up()` 返回各步返回码 / 状态块 / 能力 / 提交 / 帧 / 上传写）；
* `tests/test_display_bringup.py`：5 项断言（到达 pump、五步返回 0、状态位与能力、提交与帧、PNG 可写），
  缺检查点时整组 skip；
* `run_demo.py --bringup`：一条命令跑完整显示链并导出 `_analysis/frame_bringup.png`。

### 实跑输出（本机）
```
init (api 0x024B6FE8)        : 0x00000000
claim (api 0x024B73BC)       : 0x00000000
setmode (0x024F320C, flag=1) : 0x00000000
claim 2                      : 0x00000000
setlayers (api 0x024B72B4)   : 未回到返回桩（内部切上下文，以内核状态为准）
drv_upload (0x024F41A8)      : 0x00000000
状态块 +0x0C / 能力          : 1 / (1280, 720)
提交 / 帧 / 上传写           : 1 / 1 / 7200
```

### 两个必须写下来的约束
1. **必须有检查点**：显示任务要到 tick≈11238 才批量创建；全新启动 3.6M 条（≈35 tick）时投递 107/0x01
   后 pump 命中 0（实测），所以 `--bringup` 不能在没有检查点的机器上跑（会给出提示并退出 3）；
2. **`setlayers` 的返回值不可靠**：它内部会切上下文，通常不回到返回桩；成败以
   `state+0x18`（层数）与 `state+0x1C` 是否被写为准。模块里已按这个口径判定。

### 测试
`pytest tests -q` → **170 项全过**（原 165 + 新增 5）。
