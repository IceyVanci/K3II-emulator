# E50：不靠「直投」走固件自己的 SVC 向量 —— 定位到具体阻塞点（2026-12-14 04:0x）

脚本：`_analysis/m33_svc_vector.py` / `m33b_svc_redirect.py` / `m33d_svc_when_loaded.py` / `m33e_lowitcm_full.py`

## 1. 问题

`k3ii/engine/secondcore.py` 默认 `svc_entry="lr_pc"`：SVC 触发后直接把 PC 设到共享分派器 0x020B4EC4 —— 这是模拟器偏离
（真机 MMU 一开低 1 MB 是 XN，SVC 向量 0x08 取指会失败，E48）。本实验：清 XN 后让固件自己的向量路径跑，能不能顶替直投？

## 2. 结果

| 做法 | 结果 |
|---|---|
| A. 直投（`lr_pc`，现状） | SVC 1175 次全部到 0x020B4EC4；里程碑 9/9；末 pc 0x020B25B0 |
| B. `svc_entry="vector"`（engine 自带） | 只处理 1 个 SVC 就停：末 pc 0x37A8。**engine 在 vector 模式写 LR=pc+4**（此时 pc 已越过 SVC），比真机多 4，固件读 [lr-4] 拿到错误号 |
| C. 重定向（`lr_pc` + 钩子把 PC 改到 0x08，LR 由 engine 正确写） | 只处理 1 个 SVC 就**卡在 0x381C**；固件 SVC 入口 0x377C 命中 1 次，未到 0x020B4EC4 |
| D. 同 C，但只在 0x377C 已装载后才重定向 | 与 C 相同（排除早期零区） |

## 3. 卡点定位（m33e 反汇编低 ITCM，200,000 条后 dump）

固件自己的 SVC 向量链是：

```
0x08  ldr pc,[pc,#0x18] -> 0x28 (0x377C)
0x377C push {r0,r1}; mrs r1,spsr; tst r1,#0x20（T 位）
       r1 = [lr-4]（ARM）或 [lr-2]（Thumb）; bic 高 8 位; subs r1,#6
       bmi 0x38F8            ; SVC 0..5  -> pop {r0,r1}; b 0x0100F800（再到 0x020B4EC4）
       cmp r1,#0xa; ldrls pc,[pc,r1,lsl#2]   ; SVC 6..0x10 -> 表 0x37AC
```

表 0x37AC（11 项，已读）：0x37D8 / 0x37F4 / 0x380C / **0x381C** / 0x3834 / 0x384C / 0x3870 / 0x3898 / 0x38C0 / 0x38D0 / 0x38E4，
其中 0x380C/0x381C/0x3834/0x384C/0x3870/0x3898/0x38A4 全是 **cache/TLB 维护**（`mcr p15,0,r0,c7,...`），
而 **0x381C 是一个等待循环**：

```
0x381C  mrc p15,0,apsr,c7,c10,3     ; 读 cache 维护完成位
0x3820  bne 0x381C                 ; 没完成就继续等
```

⇒ **重定向之后卡住的不是投递错误，是固件在做 SVC #6..#0x10 的 cache 维护，而 Unicorn 对这条 CP15 读不返回「完成」**，
固件按真机语义永远等下去（0xE50 条内 0 进展）。

## 4. 结论（三条，都可引用）

1. **向量路径本身是通的**：清 XN 后 0x08 → 0x377C 真的执行了；SVC 0..5 的分支会经 0x38F8 → 0x0100F800 走向 0x020B4EC4，
   与直投**同一个终点** —— 所以直投在语义上不算错，只是跳过了前奏。
2. **新保真度缺口**：SVC 6..0x10（cache 维护）在 Unicorn 上不能完成（`mrc p15,0,r0,c7,c10,3` 的完成位不置位），
   固件会自旋。直投之所以「能跑」，是因为它把这些 SVC 也送到共享分派器、绕过了 cache 维护。
3. **engine 的 `svc_entry="vector"` 有 LR+4 偏差**（`secondcore.py` 里 `lr_val = pc + 4`），不要拿它做保真度实验；
   要实验请用「lr_pc + 钩子改 PC 到 0x08」这种写法（m33b 的做法）。

## 5. 下一步

* 若要把直投换成真向量路径：需要先给 Unicorn 补 CP15 c7 的「完成」语义（或把 cache 维护 SVC 映射成宿主侧 no-op 并置完成位），
  这属于「补缺失硬件/语义」，必须显式标注；
* 在此之前，直投**继续保持显式标注的偏离**（入口 §10.5、诚实边界第 10 条），不写成固件行为。
