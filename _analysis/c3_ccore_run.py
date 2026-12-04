
# -*- coding: utf-8 -*-
"""第一次尝试：把 C-Core（SoC 内第二核）跑起来。

依据（已在镜像里复核）：
  0x02000420  等待 0xC0001FFC == 0xA55A5AA5
  0x02000434  ldr r0,=0x02020100 ; bx r0      <- C-Core 入口
  A9 在 pc=0x022EC3BC 写 0xA55A5AA5 释放（实测 ins=668382）

做法：先把 A9 跑到释放之后，再把它的内存状态整体搬给一个新的 Unicorn 实例，
从 0x02020100 开始执行 C-Core。
"""
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, ".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu

IMG = open("_analysis/p0_image.bin", "rb").read()

# ---- 1. A9 跑到释放之后 ----
print("== 1. A9 跑到释放之后 ==")
a9 = Cpu(IMG, mode="discovery", with_devices=True)
a9.timer_enable = True
st = a9.run(max_ins=800_000)
print("   A9 stop=%s ins=%d" % (st["stop_reason"], st["instructions"]))
word = int.from_bytes(bytes(a9.mu.mem_read(0xC0001FFC, 4)), "little")
print("   0xC0001FFC = 0x%08X  (应为 0xA55A5AA5)" % word)
reply = int.from_bytes(bytes(a9.mu.mem_read(0xC0001FF8, 4)), "little")
print("   0xC0001FF8 = 0x%08X  (C-Core 的应答，应为 0)" % reply)

# ---- 2. 建 C-Core ----
print("")
print("== 2. 建 C-Core（ARMv5TE / ARM926 类）==")
uc = unicorn.Uc(unicorn.UC_ARCH_ARM, unicorn.UC_MODE_ARM)
for model in ("UC_CPU_ARM_ARM926EJ_S", "UC_CPU_ARM_ARM926", "UC_CPU_ARM_ARM_ANY", "UC_CPU_ARM_ARM1176"):
    m = getattr(unicorn, model, None)
    if m is None:
        continue
    try:
        uc.ctrl_set_cpu_model(m)
        print("   CPU 模型: %s" % model)
        break
    except Exception as e:
        print("   %s 不可用: %r" % (model, e))

# ---- 3. 映射并搬运内存 ----
REGIONS = [
    (0x02000000, 0x01000000),   # ROM（整个镜像，XIP）
    (0x01000000, 0x00100000),   # On-Chip SRAM（C-Core 会往里搬代码）
    (0xC0000000, 0x00010000),   # 共享 SRAM（握手）
    (0x40000000, 0x00010000),   # DRAM 前 64 KB
]
print("")
print("== 3. 搬内存 ==")
for base, size in REGIONS:
    try:
        data = bytes(a9.mu.mem_read(base, size))
    except Exception:
        data = None
    try:
        uc.mem_map(base, size)
    except Exception:
        pass
    if data is not None:
        try:
            uc.mem_write(base, data)
        except Exception as e:
            print("   0x%08X 写入失败: %r" % (base, e))
    print("   0x%08X size 0x%X  搬入=%s" % (base, size, data is not None))

# ---- 4. 从 C-Core 入口跑 ----
print("")
print("== 4. 从 0x02020100 执行 C-Core ==")
uc.reg_write(UC_ARM_REG_SP, 0xC0008000)
uc.reg_write(UC_ARM_REG_CPSR, 0x13 | 0x40)   # SVC，IRQ 关
hits = {}
trace = []
def oncode(uc_, address, size, user):
    if len(trace) < 400:
        trace.append(address)
    if 0x020DAC00 <= address < 0x020DB000:
        hits[address] = hits.get(address, 0) + 1
h = uc.hook_add(unicorn.UC_HOOK_CODE, oncode)
try:
    uc.emu_start(0x02020100, 0, count=3_000_000)
    why = "count 用尽"
except unicorn.UcError as e:
    why = "UcError: %s" % e
finally:
    uc.hook_del(h)
print("   停止原因: %s" % why)
print("   执行到的 PC 数: %d" % len(trace))
if trace:
    print("   前 16 个 PC:", " ".join("0x%08X" % a for a in trace[:16]))
    print("   最后 8 个 PC:", " ".join("0x%08X" % a for a in trace[-8:]))
print("   （0x020DAC00-0x020DAFFF 是 ep_notes 说的 0xD898 字节搬移源）命中: %s" % (hits or "无"))
