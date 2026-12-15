# m43：m42 两条「未实测」的只读回读 — 旧 SCTLR 值 与 pabt 入口 SPSR（2026-12-16 02:2x）

> 目的：把 m42 的两条「推断/代码核对」升级为**实测回读**：
> ① `_analysis/m42_semantics_audit.md` §4-3「SPSR_abt 写入值无实测回读」；② §4-4「旧 SCTLR 值 0x00C50078 为算术反推」。
> 脚本：`_analysis/m43_readback_probe.py`（**不改 k3ii 代码**：运行时把 `SC2.SecondCore` 换成子类，在 uc 上挂一个 `UC_HOOK_CODE`）。
> 结果：`_analysis/m43_readback_result.json`；运行：`& $PY _analysis/m43_readback_probe.py`（600k fatal_exec 一笔，约 4–5 s）。

## 方法

- `Core2boot.boot(cpu, max_ins=600_000, mmu='strict', fatal_exec=True)`，只把 `secondcore.SecondCore` 临时换成子类（`super().__init__` 后 `uc.hook_add(UC_HOOK_CODE, hook)`）。
- hook 在四个地址读寄存器：`0x020B4D2C`（0x020B4D28 的 `mrc p15,0,r1,c1,c0,0` 之后第一条 orr → r1 = 读到的旧 SCTLR）、
  `0x020B4D44`（`mcr` 前 → r1 = 即将写入值）、`0x020B4D48`（写后 → `UC_ARM_REG_C1_C0_2` 回读）、
  `0x00003764`（pabt handler 第一条 → CPSR/SPSR/LR）。

## 实测（回读）

| 项 | 地址 | 值 | 说明 |
|---|---|---|---|
| **旧 SCTLR（mrc 读回）** | 0x020B4D2C 的 r1 | **0x00C50078** | m42 的算术反推得到 **实测确认**（`old & ~0x100 = 0x00C50078` 正好） |
| 即将写入的 SCTLR | 0x020B4D44 的 r1 | **0x00C5127F** | 与 m27b/m41 一致 |
| 写后 C1_C0_2 回读 | 0x020B4D48 | **0** | 与 m31c 旧结论一致：Unicorn 2.1.4 的 C1_C0_2 回读=0 **不可作证**（不能据此说没写入） |
| **pabt handler 入口 CPSR** | 0x3764 | **0x20000197** | E56 后（A=1,I=1,F 保留）——与 0x20000010 的旧 CPSR 一致：`0x20000000+0x17+0x180` |
| **pabt handler 入口 SPSR** | 0x3764 | **0x20000010** | **实测回读**（m42 之前只有代码核对）；= 故障时 CPSR |
| pabt handler 入口 LR | 0x3764 | **0x40** | = 0x3C+4（pabt LR 语义） |

- 旧 SCTLR 0x00C50078 的位：`M=0, A=0, C=0, I=0, V=0`，bit9(R)=0；固件 OR 0x1207 → 0x00C5127F（M=1）。
- **仍未能验证**：bit9(R) 写入后是否真的存住（Unicorn 回读总为 0）；ARM ARM DDI0406C 原文；真机未验证。
