
# -*- coding: utf-8 -*-
"""m15_r08d —— 用切换函数的 r0（任务对象）反查 TCB 槽位，再找「真正的任务入口」字段。"""
import os, sys, struct, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
for p in (ROOT,HERE):
    if p not in sys.path: sys.path.insert(0,p)
import profiles
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_PC, UC_ARM_REG_LR
from capstone import *
IMG=open(os.path.join(HERE,"p0_image.bin"),"rb").read(); BASE=0x02000000
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
TB,ST=0x409F8008,0xF0
SW=0x0213EE24

cpu,_=profiles.build("P-resume"); mu=cpu.mu
def u32(a):
    try: return int.from_bytes(bytes(mu.mem_read(a,4)),"little")
    except Exception: return None
def u8(a):
    try: return int.from_bytes(bytes(mu.mem_read(a,1)),"little")
    except Exception: return None

def tcb_index_of(obj):
    for s in range(96):
        ctx=u32(TB+s*ST+0x0C)
        if ctx==obj: return s
    return None

def looks_like_code(a):
    if a is None or not (0x02000000 <= a < 0x03000000): return False
    ins=list(md.disasm(bytes(IMG[a-BASE:a-BASE+8]), a))
    return bool(ins) and ins[0].mnemonic in ("push","mov","ldr","sub","add","str","stmdb","b","bl","bx")

seen={}
def hook(uc, address, size, user):
    obj=uc.reg_read(UC_ARM_REG_R0)
    if obj in seen: return
    s=tcb_index_of(obj)
    rec={"obj":obj,"slot":s,"words":[],"ctx":[]}
    if s is not None:
        b=TB+s*ST
        rec["words"]=[u32(b+i*4) for i in range(8)]
        rec["state"]=u8(b+0x3B)
    if obj:
        rec["ctx"]=[u32(obj+i*4) for i in range(20)]
    seen[obj]=rec
h=mu.hook_add(UC_HOOK_CODE, hook, None, SW, SW)
target=cpu.ins+4_000_000; entry=mu.reg_read(UC_ARM_REG_PC); cpu._stop_reason=""
try: cpu.run(entry=entry, max_ins=target)
except Exception as e: print("异常 %r"%(e,))
mu.hook_del(h)
print("切换函数在此期间收到 %d 个不同任务对象" % len(seen))
for obj,rec in list(seen.items())[:6]:
    print()
    print("任务对象 0x%08X → TCB 槽位 %s（状态 %s）" % (obj, rec["slot"], rec.get("state")))
    print("  TCB 前 8 字：%s" % " ".join("0x%08X"%(w or 0) for w in rec["words"]))
    print("  对象前 20 字：")
    for k,w in enumerate(rec["ctx"]):
        tag="  <== 像代码" if looks_like_code(w) else ""
        print("     +0x%02X = 0x%08X%s" % (k*4, w or 0, tag))
