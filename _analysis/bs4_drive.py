
"""零补丁：用我们合成的描述块调用固件自己的层上传函数 0x024F4D14，验证寄存器语义。"""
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
def u32(a):
    try: return int.from_bytes(bytes(uc.mem_read(a,4)),"little")
    except Exception: return 0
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
desc=[N,A,B,C,DD,E,0x1234,F,G,H]
uc.mem_write(D, b"".join(struct.pack("<I",x) for x in desc))
pc0=uc.reg_read(UC_ARM_REG_PC); cpsr0=uc.reg_read(UC_ARM_REG_CPSR)
c._pending_irq=None; c._irq_due=False; c._due_irq=None; c._wfi_resume=None
c.timer_enable=False; c.irq_period=0
uc.reg_write(UC_ARM_REG_CPSR,cpsr0|0x80)
uc.reg_write(UC_ARM_REG_LR,STUB); uc.reg_write(UC_ARM_REG_SP,BASE+0x3F00)
uc.reg_write(UC_ARM_REG_R0,D)
o={"ok":False}
def p0(uc,address,size,user):
    if address==STUB: o["ok"]=True; unicorn.Uc.emu_stop(uc)
h=uc.hook_add(unicorn.UC_HOOK_CODE,p0)
c.max_ins=c.ins+200000; c._stop_reason=""
st=c.run(entry=0x024F4D14, max_ins=c.max_ins)
uc.hook_del(h)
print("调用结果: 返回=%s stop=%s ins=%d"%(o["ok"],st["stop_reason"],st["instructions"]))
print("")
print("0x2080001C (= count | param<<8) = 0x%08X"%(u32(0x2080001C)))
print("")
print("阵列 A → 0x20810000 前 16 字:")
print("   %s"%(" ".join("0x%08X"%u32(0x20810000+i*4) for i in range(16))))
print("阵列 B → 0x20811000 前 16 字:")
print("   %s"%(" ".join("0x%08X"%u32(0x20811000+i*4) for i in range(16))))
print("阵列 C → 0x20812000 前 16 字:")
print("   %s"%(" ".join("0x%08X"%u32(0x20812000+i*4) for i in range(16))))
print("阵列 D → 0x20814000 前 8 字:")
print("   %s"%(" ".join("0x%08X"%u32(0x20814000+i*4) for i in range(8))))
print("阵列 E → 0x20818000 前 8 字:")
print("   %s"%(" ".join("0x%08X"%u32(0x20818000+i*4) for i in range(8))))
