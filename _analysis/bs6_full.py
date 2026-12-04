
"""修正描述块语义后重跑：+0x18 是第二段的计数（不是参数）。"""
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
except Exception: uc.mem_map(BASE,0x8000)
STUB=BASE+0x7FF0
uc.mem_write(STUB, b"\xFE\xFF\xFF\xEA")
def u32(a):
    try: return int.from_bytes(bytes(uc.mem_read(a,4)),"little")
    except Exception: return 0
N=2; M=2
D=BASE+0x1000
A=BASE+0x1100; B=BASE+0x1200; C=BASE+0x1300; DD=BASE+0x1400; E=BASE+0x1500
F=BASE+0x1600; G=BASE+0x1700; H=BASE+0x1800
uc.mem_write(A, b"".join(struct.pack("<I",0xA0000000+i) for i in range(N*8)))
uc.mem_write(B, b"".join(struct.pack("<H",0xB000+i) for i in range(N*8)))
uc.mem_write(C, b"".join(struct.pack("<I",0xC0000000+i) for i in range(N*8)))
uc.mem_write(DD,b"".join(struct.pack("<H",0xD000+i) for i in range(N*4)))
uc.mem_write(E, bytes((0xE0+i)&0xFF for i in range(N*32)))
uc.mem_write(F, b"".join(struct.pack("<I",0xF0000000+i) for i in range(M*8)))
uc.mem_write(G, b"".join(struct.pack("<I",0x60000000+i) for i in range(M*8)))
uc.mem_write(H, b"".join(struct.pack("<I",0x70000000+i) for i in range(M*4)))
uc.mem_write(D, b"".join(struct.pack("<I",x) for x in [N,A,B,C,DD,E,M,F,G,H]))
pc0=uc.reg_read(UC_ARM_REG_PC); cpsr0=uc.reg_read(UC_ARM_REG_CPSR)
c._pending_irq=None; c._irq_due=False; c._due_irq=None; c._wfi_resume=None
c.timer_enable=False; c.irq_period=0
uc.reg_write(UC_ARM_REG_CPSR,cpsr0|0x80)
uc.reg_write(UC_ARM_REG_LR,STUB); uc.reg_write(UC_ARM_REG_SP,BASE+0x7F00)
uc.reg_write(UC_ARM_REG_R0,D)
o={"ok":False}
def p0(uc,address,size,user):
    if address==STUB: o["ok"]=True; unicorn.Uc.emu_stop(uc)
h=uc.hook_add(unicorn.UC_HOOK_CODE,p0)
c.max_ins=c.ins+200000; c._stop_reason=""
st=c.run(entry=0x024F4D14, max_ins=c.max_ins)
uc.hook_del(h)
print("返回=%s stop=%s 停在 pc=0x%08X"%(o["ok"],st["stop_reason"],uc.reg_read(UC_ARM_REG_PC)))
print("0x2080001C = 0x%08X   (期望 M<<8|N = 0x%08X)"%(u32(0x2080001C),(M<<8)|N))
print("")
for name,addr,n in [("A",0x20811000,8),("B",0x20812000,8),("C",0x20813000,8),
                    ("D",0x20814000,6),("E",0x20818000,6),
                    ("F",0x20811000+0x1000,6),("G",None,0),("H",None,0)]:
    if addr is None: continue
    print("  %s → 0x%08X : %s"%(name,addr," ".join("0x%08X"%u32(addr+i*4) for i in range(n))))
print("")
print("  0x20810000 前 8 字 : %s"%(" ".join("0x%08X"%u32(0x20810000+i*4) for i in range(8))))
print("  0x20812000+0x1000 : %s"%(" ".join("0x%08X"%u32(0x20813000+0x1000+i*4) for i in range(6))))
print("  0x20820000 前 8 字 : %s"%(" ".join("0x%08X"%u32(0x20820000+i*4) for i in range(8))))
