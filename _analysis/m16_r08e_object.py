
# -*- coding: utf-8 -*-
"""m16_r08e —— 切换函数 r0 到底是什么对象：dump 其内存 + 反查 TCB/上下文。"""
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
cpu,_=profiles.build("P-resume"); mu=cpu.mu
def u32(a):
    try: return int.from_bytes(bytes(mu.mem_read(a,4)),"little")
    except Exception: return None
def codey(a):
    if a is None or not (0x02000000 <= a < 0x03000000): return False
    ins=list(md.disasm(bytes(IMG[a-BASE:a-BASE+4]), a))
    return bool(ins) and ins[0].mnemonic in ("push","mov","ldr","add","sub","str","b","bl","bx","stmdb","cmp")

seen={}
def hook(uc, address, size, user):
    obj=uc.reg_read(UC_ARM_REG_R0)
    if obj in seen or len(seen)>=3: return
    words=[u32(obj+i*4) for i in range(16)]
    # 反查：TCB 的 +0x0C 是否等于 obj，或等于 obj 的某字段
    slots=[s for s in range(96) if u32(TB+s*ST+0x0C)==obj]
    ctxmatch={}
    for k,w in enumerate(words):
        if w:
            hits=[s for s in range(96) if u32(TB+s*ST+0x0C)==w]
            if hits: ctxmatch[k]=hits[:4]
    seen[obj]={"lr":uc.reg_read(UC_ARM_REG_LR),"words":words,"slots":slots,"ctxmatch":ctxmatch}
h=mu.hook_add(UC_HOOK_CODE, hook, None, 0x0213EE24, 0x0213EE24)
target=cpu.ins+3_000_000; entry=mu.reg_read(UC_ARM_REG_PC); cpu._stop_reason=""
try: cpu.run(entry=entry, max_ins=target)
except Exception as e: print("err %r"%(e,))
mu.hook_del(h)
print("抓到 %d 个任务对象" % len(seen))
for obj,rec in seen.items():
    print("obj=0x%08X lr=0x%08X  TCB槽=%s" % (obj, rec["lr"], rec["slots"] or "无"))
    for k,w in enumerate(rec["words"]):
        tag=""
        if codey(w): tag=" [像代码]"
        if k in rec["ctxmatch"]: tag += " [== 某 TCB 的 ctx, 槽 %s]" % (rec["ctxmatch"][k],)
        print("   w[%02d]=0x%08X%s" % (k, w or 0, tag))
