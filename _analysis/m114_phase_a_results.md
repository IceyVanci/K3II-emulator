> **Post-D 可选补充（m120）**：E4 可选读者侧映射后以只读动态 watch 做了 E4-lite（P-cold 读4,355/写1,256仅4真登记槽；P-resume 10M条读0写0；无空槽客户端证据；不改本报告 E1–E3 全负/止损/不可解锁结论）。

# m114 · v35.0 Phase A 只读时间盒：E1 投递归因 / E2 C-Core 诊断副作用 / E3 强制三工作位上限（全部负结果）

> 2026-12-20 03:34–03:37 本机；基线 `7df423d`（Phase C4 最终收据）。依据 `_analysis/m107_phase_a_scout.md` §3；**只读固件/镜像/检查点（仅内存加载/内存改写，不保存/不改文件/不改引擎/k3ii 产品代码）**；时间盒一次，每臂独立进程、无自动重试、无 Tk/UI。结果均为负；不移除/改写“宿主演示/非真机/非固件像素”标注，不声称解锁。

## 1. 约束与资产完整性

- 三份脚本 `_analysis/phase_a/e1_wakecore_origin.py` / `e2_core2_diag_probe.py` / `e3_workbit_upper_bound.py`；输出 `e1_output.txt`（9,268B）/`e2_output.txt`（1,730B）/`e3_output.txt`（3,897B）；全部只读资产、只写标准输出（由调用者重定向）。
- 运行前/后 sha256+mtime_ns：`_analysis/p0_image.bin` sha256 `1b87bf35b290e4b4e8910beb4055c34f97504b65e249ad65e5ccc0402bd14cfc`（16,838,656B）；`_checkpoints/boot.k3s` sha256 `9bbf202b4ada8b9de6e26d971cb0f7a753e86a836b875808598cdd81b16add42`（859,973B）；每次 `ASSET_UNCHANGED=True`。
- 未改 `k3ii/engine/*`、外设、`_checkpoints/`、`p0_image.bin`、`tests/`、产品 UI；未调用 `snapshot.save`/make_checkpoint；未启动 Tk；未跑 pytest/gate。诊断/强制投位属**宿主反事实**，非自然调度/非真机语义。

## 2. E1 · 0x0212A810 投递归因（P-cold / P-resume 各 20M 预算）

- 参数口径（`m107` 更正）：入口 `0x0212A810` 取 r0=事件表基址 `0x40A01808`、r1=handle；掩码在 r5。早期版本脚本误把 r0 当 handle、r5==0x80 当 tick；按 m107 更正为 **handle=r1、mask=r5、tick=mask 0x02（handle128）** 后重跑；旧误分类输出已弃用不引用。
- 上下文：`UC_HOOK_BLOCK` 保留最近 24 个基本块起点（不是逐指令 32 环；为控制开销的明确偏差）；每次入口完整记录 r0..r7/CPSR/SP/LR/栈顶 8 字；另挂 0x0212A6E0 / 0x0212A7DC 对照与 `0x2080001C` 写钩子。

### E1.1 P-cold（复位起跑，预算 20,000,000）

- 实际执行 **3,539,094** 条后 `idle-wfi` 自然停止（未耗尽预算）；wall 9.0s；ticks=0；guard=1；`writes_2080001C=0`。
- **N_deliver=2**：ins 3,518,932（handle `0x14`=20，mask `0x80000000`）与 ins 3,520,978（handle `0x16`=22，mask `0x80000000`）；均 CPSR mode `0x13`（SVC）、LR `0x215203C`、SP `0x40A0DD60`、r0 `0x40A01808`；对照 `post_7DC` 命中 2。
- 基本块环末段（两次相同）：`0x263017c,0x2630180,0x2712d0c,0x2712d28,0x2748d78,0x270c3cc,0x27b1610,0x2544cb4,0x22ec204,0x22ec22c,0x22ec234,0x22ec2a8,0x2151ec0,0x2151ee8,0x2151ef0,0x2151f28,0x2151f38,0x2151f50,0x2151f64,0x2151f80,0x212a7dc,0x212a7f4,0x212a800,0x212a80c`。
- 无 tick 投递；target 105/106/107 命中 0；结束三对象位图 +0x1C 全 0；`[0x2080001C]=0`。

### E1.2 P-resume（从 `boot.k3s` 恢复，ins 1.14e9 / ticks11,399，+20,000,000）

- 实际执行 **20,000,000**（1,160,000,000）；wall 2.7s；ticks 11,399→**11,599**（+200）；stop=`max-instructions`；guard=1；`writes_2080001C=0`。
- **N_deliver=105**，按 (handle=r1, mask=r5)：
  - **(0x80=128, 0x02) × 100** = tick；
  - **(0x3C=60, 0x80000) × 2**：ins 1,140,200,960（tick 11,401）、ins 1,157,000,945（tick 11,569）；
  - **(0x79=121, 0x04) × 2**：ins 1,144,800,945（tick 11,447）、ins 1,154,800,945（tick 11,547）；
  - **(0x7E=126, 0x04) × 1**：ins 1,149,200,962（tick 11,491）；
  - 非 tick 共 **5**；tick 共 100。
- 所有 105 次 CPSR mode 均 `0x13`（SVC），LR 均 `0x215203C`，r0 均 `0x40A01808`；tick 的 r1=0x80、r5=0x02、sp=0x40A16F08（非 tick 见原始输出寄存器/栈；栈顶如 `[0,1610613139,1076920776,1076920816,0,248]`）；环末段显示公共路径经 `0x21294f8,0x22f4f50,0x22f4f58,0x27840a0,<caller-specific>,0x270c3cc,0x27b1610,0x2544cb4,0x22ec204..0x22ec2a8,0x2151ec0..0x2151f90,0x212a7dc,0x212a7f4,0x212a800,0x212a80c`。
- 对照 `post_7DC` 计数 105（环中确实经 0x212a7dc→…→0x212a810）；**target 105/106/107 命中 0**；三对象位图 +0x1C 最终全 0；`[0x2080001C]=0`；`post_7DC` 与 `0x212A810` 频率一致提示两者在同路径，但本次只做入口/环观察，不据此断言源码级调用关系。

### E1 判定

- P-resume 20M（200 tick）只出现 tick（handle128/mask0x02）与 5 次固定小集合非 tick（handles 60/121/126；masks 0x80000/0x04），**无任何 handle 105/106/107 或可生成其工作位的周期任务上下文**；P-cold 仅启动前 2 次 handle20/22 mask0x80000000 后 idle-wfi。负结果，与 m107 预期一致；不解释为“硬件/真实机永不投递”，只限本镜像/本窗口/只读条件。

## 3. E2 · C-Core 诊断态 2,000,000 条副作用探针（非真机语义）

- 宿主 A9 交班字 `0xA55A5AA5`；SecondCore 按协议启动，第 16,480 条跳过 SCTLR 写（`PC 0x020B4D44→0x020B4D48`；`sctlr_skips=1`，`skips=4`）；实际执行 **2,000,000** 条（20 块），停因 `count`，wall 1.91s；末 PC `0x01004620`，CPSR `0x60000010`；spin=2，handoff_delivered=True；SVC `{2: 1445}`。
- 里程碑与 m27a/E41 一致：MS_CORE2_MAIN ins=23、MS_COPY_DONE 16,485、MS_THUNK 418,334、MS_LOW_3C 418,335、MS_LOW_40 418,336、MS_SRAM_LOOP 418,337（7 次）。
- **全部副作用为 0**：REG_API/STUB_FILL/REG_IMPL=0；WAKE_CORE/POST_EVENT/EVENT_HELPER=0；PRESENT_CTOR/PRESENT_1E1C/PRESENT_4DB0/LAYER_PRESENT/COMMIT_WRAP/API_UPLOAD/DRV_UPLOAD/LAYER_UPLOAD/DRAW_STRING/DISP_INIT/DISP_SETMODE=0；KEY_SUB_SAMPLE/KEY_POLL/KEY_COLLAPSE=0（key r0/r1 空）；服务表 `/EVENT_TABLE_A/EVENT_TABLE_B/DISPLAY_STATE/DESCRIPTOR` 写均 0。
- 状态快照：`[0x40A02508/28/48+0x1C]` 位图 0/0/0；`[0x40006944]` 前 4 字 `[1,0,1074197748,1]`；`[0x4041E87C]=0`（原样记录；该诊断态值不同于 P-resume 基线 0xFFFFFFFF，但无 display init/提交/层上传/UI 命中，不构成阳性解锁证据）。
- 用入库脚本 `_analysis/phase_a/e2_core2_diag_probe.py` 复跑：wall 1.89s、executed=2,000,000、reason=count、SVC {2:1445}、E2_VERDICT=NEGATIVE、ASSET_UNCHANGED=True（20 块/里程碑一致）。
- 判定：**NEGATIVE**。即使按非真机诊断越过 XN/MMU 卡点跑满 2M，C-Core 也不会登记服务、投事件、初始化显示或采样按键；“把 C-Core 跑通就会补服务/事件/显示”的假说在本诊断模式下被否定（不能外推真机/修好 MMU 后语义）。

## 4. E3 · 成熟态强制补 105/106/107 工作位上限（宿主反事实）

- **对照臂（无注入，10,000,000 条）**：起始 ins 1.14e9/ticks11,399，PC 0x02151A30；执行 10M→1.15e9，ticks11,499，wall1.82s；PRE/POST slot65/66/67 state 均 [2,2,2]，位图 +0x1C [0,0,0]；DPU/LAYER/DISP/DESCRIPTOR 写 0；全部 watch 0；commit/UI14/upload=0；display handle `0xFFFFFFFF`。**NEGATIVE**。
- **测试臂（只注入三个工作位，20,000,000 条）**：
  - `GuestCall.post_event(105,0x04)`、`(106,0x01)`、`(107,0x01)` 均返回 **True**；紧接着位图 +0x1C `[4,1,1]`，slot65/66/67 state `[1,1,1]`（POST_VERIFY 成功；宿主反事实成立）。随后恢复定时器配置（P-resume timer=True/irq29/period0/irq_start=+500k；仅宿主注入用）继续固件自身运行。
  - 实际执行 20M（1,160,000,471），ticks 11,599，wall41.96s，stop=max-instructions；最终 slot65/66/67 state `[2,1,1]`、wait `[1084237032,1084237096,1084237128]`；位图 +0x1C 最终 `[0,2,1]`。
  - **部分写**：DPU 窗口写 **7,088** 次，全部集中在 offset **0x500**（bit `0x200` 触发位；无 0x1C 提交写）；DISPLAY_STATE 写 7,088 次（仅记录到 offset 0x20 值 0 的前 24 个样本；其余未逐一列出）；LAYER_A/LAYER_B 写 0；DESCRIPTOR 写 0。
  - **失败判据**：`COMMIT_WRITES_2080001C=0`；`LAYER_UPLOAD_024F4D14_HITS=0`、`024F4D40=0`；`UI14_HITS_TOTAL=0`（14 站点全 0）；`DRV_UPLOAD/API_UPLOAD/DRAW_STRING/PRESENT_CTOR=0`；`ALL_WATCH` 仅 `0x024F3C20×1`、`0x02714D8C×1`；`DISPLAY_HANDLE_4041E87C=0xFFFFFFFF` 未变。**NEGATIVE**。
- 判定：**NEGATIVE**。即使三个显示/呈现/上传工作位经固件事件 API 成功置位并唤醒等待者，20M/200 tick 内也只产生 7,088 次 DPU 触发/显示状态寄存器写（与早期 V5 部分寄存器写现象一致），**无提交寄存器写、无 layer_upload、无任一 UI/draw/present 站点、无有效显示句柄/描述符**；条件 A 不是唯一门，显示服务/驱动状态/对象初始化是独立第二道门。宿主强制投位的反事实结果，不是自然调度；无 `uc-error`/guard 提前停机。

## 5. 决策与结论（对照 m107 §4.2 决策树）

| 实验 | 结果 | 关键证据 |
|---|---|---|
| E1 投递归因 | 负 | P-resume 20M/200tick：100 tick(handle128,mask0x02)+5 非 tick(handle60/121/126)，target 105/106/107=0；P-cold 2 次 handle20/22 后 idle-wfi |
| E2 C-Core 诊断 2M | 负 | 服务/事件/显示/按键 PC 与内存写全 0；里程碑/SVC 与 E41 一致；诊断非真机 |
| E3 强制三工作位 +20M | 负 | POST_VERIFY 成功 [4,1,1]/state[1,1,1]；仅 7,088 次 DPU 0x500 + DISPLAY_STATE 写；commit/layer_upload/UI14/draw/present 全 0；handle 0xFFFFFFFF |

- 按 m107 决策树全负分支：**两层独立缺失（A9 可见工作位生产者缺位 + 显示服务/驱动状态/对象初始化第二道门），且 C-Core 单独继续跑（诊断）也不补；Phase A 在零补丁只读约束下不可解锁**。按 2–3 轮时间盒止损：不继续在 A 线新增假说、不采用修改引擎/固件/镜像/检查点/内存补丁或伪造自然调度的做法；E4 可选静态读者映射未做（不单独占轮次），留作未来若获授权/新外部参照时的可选任务。
- 产品/文档口径不变：UI 仍为宿主演示/非真机/非固件像素；不声称自然出帧、不声称解锁真机菜单；Phase A 侦察/时间盒结论加入入口/收口/验收/README/缺失项说明。
- 可复现：`python _analysis/phase_a/e1_wakecore_origin.py P-cold P-resume`（E1_BUDGET=20000000/E1_WALL=110）；`python _analysis/phase_a/e2_core2_diag_probe.py`；`python _analysis/phase_a/e3_workbit_upper_bound.py both`（E3_CONTROL_BUDGET=10000000/E3_TEST_BUDGET=20000000/E3_CONTROL_WALL=60/E3_TEST_WALL=90）。原始输出在 `_analysis/phase_a/*_output.txt`。

## 6. 限制/诚实边界

- E1 用基本块环（24 块）而非逐指令 32 PC；只能说明调用路径末段/公共跳板，不能还原完整任务调用栈。P-cold 自然 idle-wfi 于 3,539,094 条（不是 20M 完成）；P-resume 有 200 tick，均在本镜像/预算/读检查点态内。
- E2 明确非真机诊断（跳过 MMU 开位）；2M 后未继续扩到更长；末 PC 在代码 SRAM 循环；不证明真机/修好 MMU 后行为。
- E3 是宿主强制投位反事实；GuestCall 注入时清/恢复 timer 字段属宿主操作；DPU 7,088 写仅说明触发/显示状态循环发生，不代表帧上传或屏幕更新；未逐一列出全部 DISP_STATE 写偏移。
- 全部负结果不改变 C 阶段产品成果；C3 真实输入仍负（m112）；C4 便携/soak 范围见 m113。
