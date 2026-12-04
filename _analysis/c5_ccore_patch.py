
# -*- coding: utf-8 -*-
"""C-Core 第二次尝试：跳过 Unicorn 不支持的 cp15 指令（ARMv5 的 c9=cache/TCM）。

原则：这不是「改固件」，是在模拟器侧补一个 Unicorn 没实现的 CPU 功能。
每一条被跳过的指令都会被记录下来、写进报告，绝不静默。
"""
import sys, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, ".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu

IMG = open("_analysis/p0_image.bin", "rb").read()

print("== 可用的 ARM CPU 模型 ==")
avail = [n for n in dir(unicorn) if n.startswith("UC_CPU_ARM_")]
print("  " + ", ".join(avail[:40]))
print()

a9 = Cpu(IMG, mode="discovery", with_devices=True)
a9.timer_enable = True
a9.run(max_ins=800_000)
print("A9 释放字 0xC0001FFC = 0x%08X" % int.from_bytes(bytes(a9.mu.mem_read(0xC0001FFC,4)),"little"))

uc = unicorn.Uc(unicorn.UC_ARCH_ARM, unicorn.UC_MODE_ARM)
chosen = None
for model in ("UC_CPU_ARM_ARM926EJ_S", "UC_CPU_ARM_ARM926", "UC_CPU_ARM_ARM1136_R2",
              "UC_CPU_ARM_ARM1136", "UC_CPU_ARM_ARM1176"):
    m = getattr(unicorn, model, None)
    if m is None: continue
    try:
        uc.ctrl_set_cpu_model(m); chosen = model; break
    except Exception: pass
print("CPU 模型:", chosen or "（未设置，用默认）")

REGIONS = [(0x02000000, 0x01000000), (0x01000000, 0x00100000),
           (0xC0000000, 0x00010000), (0x40000000, 0x00010000)]
for base, size in REGIONS:
    try: data = bytes(a9.mu.mem_read(base, size))
    except Exception: data = None
    try: uc.mem_map(base, size)
    except Exception: pass
    if data: uc.mem_write(base, data)

# ---- 未实现指令的补丁表 ----
SKIPPED = collections.Counter()
SKIP_SITE = collections.Counter()
def on_invalid(uc_, user):
    pc = uc_.reg_read(UC_ARM_REG_PC)
    try: word = int.from_bytes(bytes(uc_.mem_read(pc, 4)), "little")
    except Exception: word = 0
    SKIPPED[word] += 1
    SKIP_SITE[pc] += 1
    # 让 mrc 读到一个安全的 0（mcr 直接丢弃），然后跳过这条指令
    try: uc_.reg_write(UC_ARM_REG_R0, 0)
    except Exception: pass
    uc_.reg_write(UC_ARM_REG_PC, pc + 4)

h = uc.hook_add(unicorn.UC_HOOK_INSN_INVALID, on_invalid)

trace = []
def oncode(uc_, address, size, user):
    if len(trace) < 20000: trace.append(address)
h2 = uc.hook_add(unicorn.UC_HOOK_CODE, oncode)

uc.reg_write(UC_ARM_REG_SP, 0xC0008000)
uc.reg_write(UC_ARM_REG_CPSR, 0x13 | 0x40)

print()
print("== 执行 C-Core ==")
ranges = collections.Counter()
try:
    uc.emu_start(0x02020100, 0, count=2_000_000)
    why = "count 用尽"
except unicorn.UcError as e:
    why = "UcError: %s" % e
finally:
    uc.hook_del(h); uc.hook_del(h2)
print("停止:", why)
print("执行指令数:", len(trace))
for a in trace[:600]:
    ranges[(a >> 16) << 16] += 1
print("前 600 条按 64KB 页分布:", [("0x%08X" % k, v) for k, v in ranges.most_common(8)])
if trace:
    print("最后 10 个 PC:", " ".join("0x%08X" % a for a in trace[-10:]))
print()
print("被跳过的未实现指令: %d 种 / %d 次" % (len(SKIPPED), sum(SKIPPED.values())))
for w, n in SKIPPED.most_common(8):
    print("   0x%08X  x%d" % (w, n))
print("跳过点（前 8）:", [("0x%08X x%d" % (p,n)) for p,n in SKIP_SITE.most_common(8)])
