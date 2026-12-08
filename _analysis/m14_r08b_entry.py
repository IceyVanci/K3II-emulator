
# -*- coding: utf-8 -*-
"""m14_r08b —— 找 TCB 里真正的任务入口（[ctx] 里是数据指针，不是代码）。"""
import os, sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE); sys.path.insert(0,ROOT)
from capstone import *
from k3ii.engine import snapshot as S
IMG=open(os.path.join(HERE,"p0_image.bin"),"rb").read(); BASE=0x02000000
cpu,_=S.restore(IMG, S.read(os.path.join(ROOT,"_checkpoints","boot.k3s")), mode="strict", with_devices=True)
mu=cpu.mu; TB,ST=0x409F8008,0xF0
md=Cs(CS_ARCH_ARM, CS_MODE_ARM)
def u32(a):
    try: return int.from_bytes(bytes(mu.mem_read(a,4)),"little")
    except Exception: return None
def looks_like_code(a):
    if a is None or not (0x02000000 <= a < 0x03000000): return False
    off=a-BASE
    ins=list(md.disasm(bytes(IMG[off:off+8]), a))
    if not ins: return False
    i=ins[0]
    return i.mnemonic in ("push","mov","ldr","sub","add","stmdb","str","b","bl") and not i.mnemonic.endswith("eq")
for s in (0,1,2,3):
    b=TB+s*ST
    ctx=u32(b+0x0C)
    print("slot %d ctx=0x%08X  TCB 前 8 字：%s" % (s, ctx or 0,
          " ".join("0x%08X"%(u32(b+i*4) or 0) for i in range(8))))
    if not ctx: continue
    print("   ctx 前 16 字：")
    for k in range(16):
        w=u32(ctx+k*4)
        tag=""
        if looks_like_code(w): tag="  <== 像代码"
        print("     +0x%02X = 0x%08X%s" % (k*4, w or 0, tag))
