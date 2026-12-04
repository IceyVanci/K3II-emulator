# -*- coding: utf-8 -*-
"""Dump the actual argument block handed to gate 0x0230821C."""
import sys
sys.path.insert(0, ".")
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_LR
from k3ii.engine.cpu import Cpu
img=open("_analysis/p0_image.bin","rb").read()
cpu=Cpu(img, mode="discovery", with_devices=True)
rec=[]
def cb(uc,address,size,user):
    if len(rec)>=6: return
    p=uc.reg_read(UC_ARM_REG_R0)
    words=[]
    for k in range(6):
        try: words.append(int.from_bytes(bytes(uc.mem_read(p+4*k,4)),"little"))
        except Exception: words.append(None)
    rec.append({"blk":p,"w":words,"lr":uc.reg_read(UC_ARM_REG_LR)})
cpu.mu.hook_add(UC_HOOK_CODE, cb, begin=0x0230821C, end=0x0230821C)
st=cpu.run(max_ins=4000000)
print({k:st[k] for k in ("instructions","pc","stop_reason") if k in st})
print()
for r in rec:
    print("  blk=%08X  words: %s  lr=%08X" % (r["blk"], ["%08X"%w if w is not None else "????" for w in r["w"]], r["lr"]))
