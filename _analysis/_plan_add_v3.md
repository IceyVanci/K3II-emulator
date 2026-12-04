
---

# 五、开工记录（2026-12-03 23:59）

## 5.1 环境：系统 Python 已损坏，改用 DSH 内置 Python

**必须先知道这件事**：

| 项 | 状态 |
|---|---|
| `py` / 系统 Python 3.13.12 | **执行任何代码都会崩（0xC0000005 访问违例）**；`-V` 正常，`-c 'pass'` 也崩 |
| 崩溃位置（faulthandler） | `importlib._bootstrap_external.get_data` —— 读模块文件时 |
| 可用替代 | `C:\Users\16454\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe`（3.12.14） |
| 该 Python 已装 | unicorn 2.1.4、capstone（本次用 pip 装入，网络可用） |
| 验证 | `verify_all.py` 用内置 Python 跑 **24/24 全过** |

**今后所有命令请用内置 Python**：

```
$PY='C:\Users\16454\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe'
& $PY -u _analysis/verify_all.py
```

（尚未验证：pytest 是否已装。跑测试前先 `& $PY -m pip install pytest`。）

## 5.2 A-1 的第一个假设被证伪

我原以为 IRQ 表项 `+4`（0xB0→0x022F323C、0xBA→0x022F33BC、0xBB→0x022F33DC）是处理函数地址。
反汇编后发现**不是**：

```
0x022F323C  str ip,[sp,#0xc]      ← 函数中段
0x022F3240  str r2,[sp,#0x18]
0x022F3244  str r4,[sp,#0x28]
…
0x022F33DC  ldr r1,[sp,#4]        ← 近函数尾声
0x022F33F8  pop {r4,r5,r6,r7,r8,sb,sl,fp,pc}
```

而且 `+4` 的值随 IRQ 号每 +1 就 +0x20，**构成等差序列**——
这是「指向某个 0x20 步长数组的指针」，不是「各自的处理函数」。

**结论**：`[0x40308118] = 0x409F2808` 这张表可能不是我之前认为的「IRQ 分派表」，
或者表项布局与我的假设不同。**A-1 需要重做——先确认这张表到底是什么。**

这正是纪律第 5 条（不许按猜测下结论）的实例：我猜了一次，反汇编立刻推翻了。

## 5.3 A-1 修订后的步骤

| 步 | 内容 |
|---|---|
| A-1a | 找 0x409F2808 这张表**被谁写**（注册者）与**被谁读**（分派者） |
| A-1b | 反汇编 0x022F3xxx 那个大函数，看它拿这张表做什么 |
| A-1c | 若这张表不是分派表，改从 GIC 侧找：中断进入 → 向量 → 分派 |

## 5.4 B-1 尚未执行

B-1（读 ITCM 0x00000000 取 C-Core 的 7 个异常向量）因为系统 Python 崩溃而中断，
改用内置 Python 后可直接重跑 `_analysis/c11_ab_start.py`。
