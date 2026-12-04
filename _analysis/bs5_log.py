
"""同样的驱动，但把 strict 拒绝的那一条日志打出来（它指向未建模的寄存器）。"""
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import (UC_ARM_REG_R0,UC_ARM_REG_LR,UC_ARM_REG_PC,UC_ARM_REG_SP,UC_ARM_REG_CPSR)
from k3ii.engine import snapshot as S
IMG=open("_analysis/p0_image.bin","rb").read()
c,_=S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
BASE=0x0F000000
try: uc.mem_read(BASE,4)
except Exception: uc.mem_map(BASE,0x4000)
STUB=BASE+0x3FF0
uc.mem_write(STUB, b"\xFE\xFF\xFF\xEA")
N=2
D=BASE+0x1000
A=BASE+0x1100; B=BASE+0x1200; C=BASE+0x1300; DD=BASE+0x1400; E=BASE+0x1500
F=BASE+0x1600; G=BASE+0x1700; H=BASE+0x1800
uc.mem_write(A, b"".join(struct.pack("<I",0xA0000000+i) for i in range(N*8)))
uc.mem_write(B, b"".join(struct.pack("<H",0xB000+i) for i in range(N*8)))
uc.mem_write(C, b"".join(struct.pack("<I",0xC0000000+i) for i in range(N*8)))
uc.mem_write(DD,b"".join(struct.pack("<H",0xD000+i) for i in range(N*4)))
uc.mem_write(E, bytes((0xE0+i)&0xFF for i in range(N*32)))
uc.mem_write(F, b"".join(struct.pack("<I",0xF0000000+i) for i in range(N*8)))
uc.mem_write(G, b"".join(struct.pack("<I",0x60000000+i) for i in range(N*8)))
uc.mem_write(H, b"".join(struct.pack("<I",0x70000000+i) for i in range(N*4)))
uc.mem_write(D, b"".join(struct.pack("<I",x) for x in [N,A,B,C,DD,E,0x1234,F,G,H]))
pc0=uc.reg_read(UC_ARM_REG_PC); cpsr0=uc.reg_read(UC_ARM_REG_CPSR)
c._pending_irq=None; c._irq_due=False; c._due_irq=None; c._wfi_resume=None
c.timer_enable=False; c.irq_period=0
uc.reg_write(UC_ARM_REG_CPSR,cpsr0|0x80)
uc.reg_write(UC_ARM_REG_LR,STUB); uc.reg_write(UC_ARM_REG_SP,BASE+0x3F00)
uc.reg_write(UC_ARM_REG_R0,D)
c.max_ins=c.ins+200000; c._stop_reason=""
st=c.run(entry=0x024F4D14, max_ins=c.max_ins)
print("stop=%s  ins=%d  起点=%d"%(st["stop_reason"],st["instructions"],pc0 and 0))
print("停在 pc=0x%08X"%(uc.reg_read(UC_ARM_REG_PC)))
print("")
try:
    recs=list(c.journal.records)
    print("日志最后 6 条：")
    for r in recs[-6:]:
        print("   seq=%d pc=0x%08X kind=%s addr=0x%08X size=%d reason=%s"%(r.seq,r.pc,r.kind,r.addr,r.size,r.reason))
except Exception as e:
    print("读日志失败:",e)
print("")
print("0x20810000-0x20814000 摘要：")
for w in (0x20810000,0x20810400,0x20811000,0x20812000,0x20813000,0x20814000,0x20818000):
    print("   0x%08X = 0x%08X"%((w),(int.from_bytes(bytes(uc.mem_read(w,4)),"little"))))
