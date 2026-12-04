# -*- coding: utf-8 -*-
"""Observe the outcome of submit(): gate return value and stored handle."""
import sys, json
sys.path.insert(0, ".")
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_SP, UC_ARM_REG_R0, UC_ARM_REG_R4, UC_ARM_REG_R5, UC_ARM_REG_R6, UC_ARM_REG_R7
from k3ii.engine.cpu import Cpu
img=open("_analysis/p0_image.bin","rb").read()
cpu=Cpu(img, mode="discovery", with_devices=True)
rec=[]
def hook_cmp(uc,address,size,user):
    if len(rec)<40:
        rec.append({"where":"after-gate","r0":uc.reg_read(UC_ARM_REG_R0),
                    "this":uc.reg_read(UC_ARM_REG_R5),"f4":0})
def hook_epi(uc,address,size,user):
    if len(rec)<40:
        r5=uc.reg_read(UC_ARM_REG_R5)
        try: f4=uc.mem_read(r5+4,4); f4=int.from_bytes(bytes(f4),"little")
        except Exception: f4=None
        rec.append({"where":"epilogue","r0":uc.reg_read(UC_ARM_REG_R0),"this":r5,"f4":f4})
cpu.mu.hook_add(UC_HOOK_CODE, hook_cmp, begin=0x02704008, end=0x02704008)
cpu.mu.hook_add(UC_HOOK_CODE, hook_epi, begin=0x02704020, end=0x02704020)
st=cpu.run(max_ins=4000000)
print({k:st[k] for k in ("instructions","pc","stop_reason") if k in st})
print()
for r in rec[:24]:
    print("  %-12s r0=%08X this=%08X field4=%s" % (r["where"], r["r0"], r["this"], r["f4"]))
vals=[r["r0"] for r in rec if r["where"]=="after-gate"]
print()
print("gate return values seen:", [hex(v) for v in vals[:20]], "... total", len(vals))
