
# -*- coding: utf-8 -*-
"""B-2：让 C-Core 在「完整 A9 内存副本」上运行，并自己实现 ARM SVC 异常入口。

思路依据（全部上一轮实测）：
  * A9 的异常向量表就在内存 0x00000000（16KB 页，A9 启动时写入）；
    SVC 向量 -> 0x022EC204，处理程序用 [0x022EC314]=0x404A7A8C 取分发表，
    SVC 号段 4..0x1B 才走分发表，其余落到 0x022EC2F4。
  * 因此 C-Core 的 SVC 只要有落点、且共享库的全局表已经由 A9 初始化过，就能跑通。
  * 上一轮 c3/c7 只搬了 4 个区，没搬 0x00000000 页、没搬 0x404A7A8C 所在 DRAM，
    所以 SVC 无处可去 -> UC_ERR_EXCEPTION。这次全搬。
"""
import sys, os, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(here))
import unicorn
from unicorn import UC_HOOK_MEM_UNMAPPED, UC_HOOK_INSN_INVALID, UC_HOOK_INTR, UC_HOOK_MEM_WRITE
from unicorn.arm_const import (UC_ARM_REG_PC, UC_ARM_REG_SP, UC_ARM_REG_CPSR,
                               UC_ARM_REG_LR, UC_ARM_REG_SPSR, UC_ARM_REG_R0)
from k3ii.engine import snapshot as S

IMG = os.path.join(here, "p0_image.bin")
CK = os.path.join(os.path.dirname(here), "_checkpoints", "boot.k3s")
a9, _ = S.restore(open(IMG, "rb").read(), S.read(CK), mode="strict", with_devices=True)
print("A9 恢复: ins=%d" % a9.ins)
regs = list(a9.mu.mem_regions())
print("A9 内存区 %d 个:" % len(regs))
tot = 0
for b, e, p in regs:
    print("   0x%08X-0x%08X  %6d KB" % (b, e, (e-b+1)//1024))
    tot += e-b+1
print("   合计 %.1f MB" % (tot/1048576.0))
print()

# ---- 建 C-Core 实例，全量搬运 ----
uc = unicorn.Uc(unicorn.UC_ARCH_ARM, unicorn.UC_MODE_ARM)
copied = 0
for b, e, p in regs:
    size = e - b + 1
    if size > 64*1024*1024:
        continue
    try:
        data = bytes(a9.mu.mem_read(b, size))
    except Exception:
        data = None
    try:
        uc.mem_map(b, size)
    except Exception:
        pass
    if data is not None:
        try:
            uc.mem_write(b, data); copied += 1
        except Exception:
            pass
# C-Core 自己的 SRAM / 其它它可能用到的区
for base, size in ((0x00100000, 0x00100000), (0x00A00000, 0x00100000)):
    try:
        uc.mem_map(base, size)
    except Exception:
        pass
print("搬入 %d/%d 个区" % (copied, len(regs)))

print("0x00000000 前 8 字: %s" % " ".join("%08X" % int.from_bytes(bytes(uc.mem_read(4*i,4)),"little") for i in range(8)))
print("0x022EC2A8 处指令字: %08X (应为 E59FE064 = ldr lr,[pc,#0x64])" % int.from_bytes(bytes(uc.mem_read(0x022EC2A8,4)),"little"))
try:
    g = int.from_bytes(bytes(uc.mem_read(0x404A7A8C,4)),"little")
    print("0x404A7A8C = 0x%08X (SVC 分发表指针)" % g)
    if g:
        row = " ".join("%08X" % int.from_bytes(bytes(uc.mem_read(g+4*i,4)),"little") for i in range(0x1C))
        print("  分发表 [0..0x1B]: %s" % row)
except Exception as e:
    print("0x404A7A8C 读不到: %r" % (e,))
print()

# ---- 钩子 ----
SKIP = collections.Counter()
def on_invalid(u, user):
    pc = u.reg_read(UC_ARM_REG_PC)
    try: SKIP[int.from_bytes(bytes(u.mem_read(pc, 4)), "little")] += 1
    except Exception: pass
    u.reg_write(UC_ARM_REG_PC, pc + 4)
    return True
uc.hook_add(UC_HOOK_INSN_INVALID, on_invalid)

NEWP = []
def on_unmapped(u, access, address, size, value, user):
    page = address & ~0xFFF
    try:
        u.mem_map(page, 0x1000); NEWP.append(page)
    except Exception:
        pass
    return True
uc.hook_add(UC_HOOK_MEM_UNMAPPED, on_unmapped)

SVC = collections.Counter()
FIRST_SVC = [None]
def on_intr(u, intno, user):
    pc = u.reg_read(UC_ARM_REG_PC)
    w = int.from_bytes(bytes(u.mem_read(pc, 4)), "little")
    imm = w & 0xFFFFFF
    SVC[imm] += 1
    if FIRST_SVC[0] is None:
        FIRST_SVC[0] = (pc, imm, w)
    cpsr = u.reg_read(UC_ARM_REG_CPSR)
    u.reg_write(UC_ARM_REG_CPSR, (cpsr & ~0x1F) | 0x13 | 0xC0)   # 进 SVC 模式，关 IRQ/FIQ
    u.reg_write(UC_ARM_REG_SPSR, cpsr)
    u.reg_write(UC_ARM_REG_LR, pc + 4)
    u.reg_write(UC_ARM_REG_PC, 0x08)
    return True
uc.hook_add(UC_HOOK_INTR, on_intr)

WATCH = [0]
def on_write(u, access, address, size, value, user):
    if 0x40006944 <= address < 0x40007830:
        WATCH[0] += 1
uc.hook_add(UC_HOOK_MEM_WRITE, on_write, 1, 0, 0x40006944, 0x40007830)

uc.reg_write(UC_ARM_REG_CPSR, 0x13 | 0xC0)
uc.reg_write(UC_ARM_REG_SP, 0xC0008000)
pc = 0x02020100
TOTAL = 0
for rnd in range(24):
    try:
        uc.emu_start(pc, 0, count=250_000)
        TOTAL += 250_000
        pc = uc.reg_read(UC_ARM_REG_PC)
        print("轮 %2d: 25 万条跑满 pc=0x%08X  登记区写=%d  SVC=%d" % (rnd, pc, WATCH[0], sum(SVC.values())))
    except unicorn.UcError as e:
        pc = uc.reg_read(UC_ARM_REG_PC)
        print("轮 %2d: 停在 pc=0x%08X  %s" % (rnd, pc, str(e)[:90]))
        break
    if WATCH[0] > 500:
        print("   登记区有写入，提前收")
        break

print()
print("总指令 >= %d ; 自动映射新页 %d ; 跳过未实现指令 %d ; SVC 共 %d 次" % (TOTAL, len(NEWP), sum(SKIP.values()), sum(SVC.values())))
print("首个 SVC: pc=0x%08X imm=0x%X 指令字=%08X" % (FIRST_SVC[0] if FIRST_SVC[0] else (0,0,0)))
print("SVC 号分布: %s" % ", ".join("0x%X x%d" % (k, v) for k, v in SVC.most_common(10)))
print("跳过的未实现指令: %s" % ", ".join("%08X x%d" % (k, v) for k, v in SKIP.most_common(6)))
print("新映射页: %s" % " ".join("%08X" % p for p in NEWP[:20]))

REG = 0x40006944
print()
print("=== 资源登记表 ===")
got = 0
for i in range(0x13D):
    a = REG + i*12
    try:
        w = [int.from_bytes(bytes(uc.mem_read(a+4*k, 4)), "little") for k in range(3)]
    except Exception:
        break
    if w[2]:
        got += 1
        if got <= 30:
            try:
                p10 = int.from_bytes(bytes(uc.mem_read(w[2]+0x10, 4)), "little")
                m24 = int.from_bytes(bytes(uc.mem_read(w[2]+0x24, 4)), "little")
                lvl = None
                try: lvl = int.from_bytes(bytes(uc.mem_read(p10, 4)), "little")
                except Exception: pass
                print("  id 0x%03X obj=%08X +0x10=%08X +0x24=%08X [addr]=%s"
                      % (i, w[2], p10, m24, ("%08X" % lvl) if lvl is not None else "不可读"))
            except Exception:
                print("  id 0x%03X obj=%08X (对象读不到)" % (i, w[2]))
print("  共登记 %d 项" % got)
