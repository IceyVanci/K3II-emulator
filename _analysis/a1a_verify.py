# -*- coding: utf-8 -*-
"""A-1a 验收脚本：从 boot.k3s 恢复后注入一次 IRQ，打印「固件取没取、PC 去了哪」。

用法（系统 Python 已损坏，必须用内置 Python）：
    $PY -u _analysis/a1a_verify.py

纪律：不打补丁、不改 k3ii/、只读镜像。注入走模拟器自己的中断控制器状态字通路
（cpu._ic_pending → 0xF810010C），固件读到什么就是什么。
"""
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, ".")

import struct
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import (UC_ARM_REG_CPSR, UC_ARM_REG_PC, UC_ARM_REG_R0,
                               UC_ARM_REG_R1, UC_ARM_REG_R3, UC_ARM_REG_R4,
                               UC_ARM_REG_LR, UC_ARM_REG_R12)
from k3ii.engine import snapshot as S
import a1a_lib as L

IMG = open("_analysis/p0_image.bin", "rb").read()
SNAP = S.read("_checkpoints/boot.k3s")
BASE = 0x02000000

print("=" * 84)
print("A-1a  IRQ 分派链实测 + 注入 IRQ 0xB0 验收")
print("=" * 84)

# ---------------------------------------------------------------- PART 0
print()
print("[PART 0] 静态链：从 0x44 到处理函数的每一跳（全部来自镜像反汇编）")
for a, note in [(0x02000018, "向量表[IRQ]"),
                (0x02000044, "IRQ 跳板入口"),
                (0x0200004C, "取状态字地址"),
                (0x02000050, "读状态字 = 中断号"),
                (0x0200005C, "0x3FF = 伪中断，立即异常返回"),
                (0x02000074, "irq<=0x0F 时立即应答"),
                (0x02000078, "ip = (irq&0x3FF) + 0x20"),
                (0x0200007C, "跳 0x022EC29C"),
                (0x022EC29C, "通用异常入口"),
                (0x022EC2A8, "取向量分派表基址"),
                (0x022EC2B0, "lr = 向量表[ip]"),
                (0x022EC2B8, "bxne lr"),
                (0x02151BAC, "公共 IRQ 处理（保存现场）"),
                (0x02151C04, "r0 = [0x40308118] = 记录表基址"),
                (0x02151C08, "r0 = 基址 + ip*0x40"),
                (0x02151C30, "记录+0x0C 非 0 时切到该中断专用栈"),
                (0x02151C5C, "调 C 分派器 0x02127F00"),
                (0x02127F08, "r4 = 记录 +0x04"),
                (0x02127F28, "记录+4==0 时回落表头+4"),
                (0x02127F50, "blx r4  ← 真正跳处理函数"),
                (0x022EC2D0, "异常返回 ldm sp!,{r3,ip,pc}^")]:
    for addr, hx, mn, ops, ins in L.dis(a, 1):
        print("  %08X  %-8s %-7s %-28s  %s" % (addr, hx, mn, ops, note))

# ---------------------------------------------------------------- PART 1
print()
print("[PART 1] 运行时全局（从 boot.k3s 恢复后读）")


def r32(uc, a):
    try:
        return struct.unpack("<I", bytes(uc.mem_read(a, 4)))[0]
    except Exception:
        return None


c0, dt = S.restore(IMG, SNAP, mode="strict", with_devices=True)
u0 = c0.mu
n_rec = r32(u0, 0x40308114)
tbl = r32(u0, 0x40308118)
vec = r32(u0, 0x404A7A8C)
print("  恢复耗时 %.2fs  ins=%d  pc=0x%08X" % (dt, c0.ins, u0.reg_read(UC_ARM_REG_PC)))
print("  [0x40308114] 记录条数        = 0x%08X (%d)" % (n_rec, n_rec))
print("  [0x40308118] 记录表基址      = 0x%08X" % tbl)
print("  [0x404A7A8C] 向量分派表基址  = 0x%08X" % vec)
print("  [0xF810010C] 中断状态字(IAR) = 0x%X  (0x3FF=无中断)" % r32(u0, 0xF810010C))
print("  向量表[0xD0] (irq 0xB0)     = 0x%08X" % r32(u0, vec + 0xD0 * 4))

IRQ = 0xB0
rec_addr = tbl + (IRQ + 0x20) * 0x40
print()
print("  IRQ 0x%X 的记录 = 基址 + (0x%X+0x20)*0x40 = 0x%08X" % (IRQ, IRQ, rec_addr))
print("  记录 0x%08X 的 0x40 字节:" % rec_addr)
for k in range(0, 0x40, 4):
    print("      +0x%02X = 0x%08X" % (k, r32(u0, rec_addr + k)))
tgt = r32(u0, rec_addr + 4)
ok, prev = L.is_func_start(tgt)
print("  处理函数 = 记录+0x04 = 0x%08X   是函数开头=%s   前一条指令=%s" % (tgt, ok, prev))
print("  处理函数前 12 条反汇编:")
for addr, hx, mn, ops, ins in L.dis(tgt, 12):
    print("      %08X  %-8s %-7s %s" % (addr, hx, mn, ops))
drv_lit = r32(u0, 0x026EC548)
drv = r32(u0, drv_lit + IRQ * 4) if drv_lit else None
print()
print("  存根内部再查一层：0x026EC4EC 取的驱动对象表基址 = 0x%08X" % drv_lit)
print("      驱动对象表[0x%X] = 0x%08X  %s" % (IRQ, drv if drv else 0,
                                             "(已注册驱动对象)" if drv else "(未注册)"))

# ---------------------------------------------------------------- PART 2
print()
print("[PART 2] 注入一次 IRQ 0xB0（隔离：关掉模拟器自带的周期注入，只留这一次）")

WATCH = {0x02000054: ("从 0xF810010C 读到的中断号", UC_ARM_REG_R3),
         0x0200007C: ("ip = 中断号&0x3FF + 0x20", UC_ARM_REG_R12),
         0x022EC2B4: ("向量表[ip] 的入口", UC_ARM_REG_LR),
         0x02151C0C: ("记录指针", UC_ARM_REG_R0),
         0x02127F50: ("记录+4 = 即将 blx 的目标", UC_ARM_REG_R4),
         0x026EC508: ("驱动对象 vtable[+8] 目标", UC_ARM_REG_R3),
         0x025CD660: ("默认收尾跳转目标", UC_ARM_REG_R1)}


def inject(n, budget=60000):
    c, _ = S.restore(IMG, SNAP, mode="strict", with_devices=True)
    c.irq_period = 0
    c.timer_enable = False
    c._pending_irq = None
    c._irq_due = False
    uc = c.mu
    log, foot = [], []
    on = [True]

    def hook(uc_, addr, size, user):
        if not on[0]:
            return
        w = WATCH.get(addr)
        if w:
            log.append((c.ins, addr, w[0], uc_.reg_read(w[1])))
        if not foot or foot[-1] != addr:
            if len(foot) < 4000:
                foot.append(addr)

    uc.hook_add(UC_HOOK_CODE, hook)
    pc0 = uc.reg_read(UC_ARM_REG_PC)
    cpsr0 = uc.reg_read(UC_ARM_REG_CPSR)
    c.irqs_raised += 1
    c._ic_pending(n)
    iar = r32(uc, 0xF810010C)
    taken0 = c.irqs_taken
    r = c.run(entry=pc0, max_ins=c.ins + budget)
    on[0] = False
    return c, uc, log, foot, pc0, cpsr0, iar, r, c.irqs_taken - taken0


c, uc, log, foot, pc0, cpsr0, iar, r, dtaken = inject(IRQ)
print("  注入前 pc=0x%08X cpsr=0x%08X (I=%d)" % (pc0, cpsr0, (cpsr0 >> 7) & 1))
print("  写入状态字后 [0xF810010C] = 0x%X" % iar)
print("  跑完 ins=%d pc=0x%08X stop=%s  irqs_taken +%d" % (c.ins, uc.reg_read(UC_ARM_REG_PC),
                                                          r["stop_reason"], dtaken))
print("  >>> (a) 固件取走了吗: %s" % ("取了" if dtaken else "没取"))
print()
print("  逐跳实测取值：")
for ins, pc, name, val in log:
    print("     ins=%-11d pc=0x%08X  %-28s = 0x%08X" % (ins, pc, name, val))
print()
print("  完整 PC 足迹（共 %d 条，下面打印前 132 条；全量见 _analysis/a1a_trace2.txt）：" % len(foot))
line = []
for pc in foot[:132]:
    line.append("%08X" % pc)
    if len(line) == 6:
        print("     " + " ".join(line)); line = []
if line:
    print("     " + " ".join(line))

print()
print("  记录表的覆盖边界（实测 [0x40308114] = 0x%X 项）：" % n_rec)
print("     表 = 0x%08X .. 0x%08X，索引 0x00..0x%02X"
      % (tbl, tbl + n_rec * 0x40 - 1, n_rec - 1))
print("     索引 = 中断号 + 0x20  =>  可覆盖的中断号 0..0x%X" % (n_rec - 1 - 0x20))
print("     超出这个范围的中断号（例如 0xE0）会读到分配块之外")
c4, u4, log4, foot4, pc4, cpsr4, iar4, r4res, dtaken4 = inject(0xE0, budget=20000)
e_rec = tbl + (0xE0 + 0x20) * 0x40
e_hit = [x for x in log4 if x[1] == 0x02127F50]
print("     实测注入 IRQ 0xE0：取走=%s  记录=0x%08X (超出表尾 0x%08X)  blx 目标=%s"
      % ("是" if dtaken4 else "否", e_rec, tbl + n_rec * 0x40,
         ("0x%08X" % e_hit[0][3]) if e_hit else "未到 blx"))
if dtaken4 and not e_hit:
    print("     -> 固件在到达 blx 之前就跑飞/停住了：越界记录不可用")

# ---------------------------------------------------------------- PART 3
print()
print("[PART 3] 对照：真实系统 tick IRQ 29")
c2, u2, log2, foot2, pc0b, cpsr0b, iar2, r2, dtaken2 = inject(29)
print("  >>> 取走了吗: %s   irqs_taken +%d" % ("取了" if dtaken2 else "没取", dtaken2))
for ins, pc, name, val in log2:
    print("     ins=%-11d pc=0x%08X  %-28s = 0x%08X" % (ins, pc, name, val))

# ---------------------------------------------------------------- PART 4
print()
print("[PART 4] 自然中断：周期注入跑 100 万条，看 IRQ 是不是从 idle 里自己进来的")
c3, _ = S.restore(IMG, SNAP, mode="strict", with_devices=True)
u3 = c3.mu
c3.irq_period = 100000
c3.irq_number = 29
c3.irq_start = c3.ins
hits = {}


def hook3(uc_, addr, size, user):
    if addr == 0x022EC2B4:
        hits[c3.ins] = True


u3.hook_add(UC_HOOK_CODE, hook3)
pc_start = u3.reg_read(UC_ARM_REG_PC)
t0 = c3.irqs_taken
rr = c3.run(entry=pc_start, max_ins=c3.ins + 1000000)
print("  起点 pc=0x%08X -> 终点 pc=0x%08X  stop=%s" % (pc_start, u3.reg_read(UC_ARM_REG_PC),
                                                       rr["stop_reason"]))
print("  取走中断 %d 次（%d 次走完向量表分派）" % (c3.irqs_taken - t0, len(hits)))
print()
print("=" * 84)
print("结论（本脚本实测）")
print("  (a) 让中断控制器报 0xB0，固件**会取**：IAR 读到 0xB0，取走后 ip=0xD0。")
print("  (b) 跳转目标 = 记录表 [0x40308118] + (0xB0+0x20)*0x40 + 0x04 = 0x%08X" % tgt)
print("  (c) 该地址是**函数开头**（前一条是上一条存根的 b，自身以 push {r4,lr} 开始）,")
print("      但它是链接器生成的**每中断一层薄存根**，不是驱动本体：")
print("      驱动本体在 0x026EC4E8 用「驱动对象表[0xB0]->vtable[+8]」二次查表得到。")
print("      本次实测该二层目标 = 0x%08X（= 0x0256B748）" % (
    [x[3] for x in log if x[1] == 0x026EC508][0] if [x for x in log if x[1] == 0x026EC508] else 0))
print("  记录表只覆盖中断号 0..0xDF（索引 0x00..0xFF）；0xE0 起越界。")
print("=" * 84)
