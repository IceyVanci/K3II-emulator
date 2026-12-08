
# -*- coding: utf-8 -*-
"""m16_svc_trap —— 顺 svc #6 处理函数 0x02151EC0 里的间接跳转往下走，看功能码怎么派发。"""
import os, sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
for p in (ROOT,HERE):
    if p not in sys.path: sys.path.insert(0,p)
import profiles
from capstone import *
IMG=open(os.path.join(HERE,"p0_image.bin"),"rb").read(); BASE=0x02000000
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
def iw(a): return struct.unpack_from("<I", IMG, a-BASE)[0]
cpu,_=profiles.build("P-resume"); mu=cpu.mu
def u32(a):
    try: return int.from_bytes(bytes(mu.mem_read(a,4)),"little")
    except Exception: return None
def show(a, n=0x40, label=""):
    print("=== %s 0x%08X ===" % (label or "", a))
    for i in md.disasm(bytes(IMG[a-BASE:a+n-BASE]), a):
        print("   0x%08X  %-8s %s" % (i.address,i.mnemonic,i.op_str))
    print()

# 0x02151EE8  ldr ip,[pc,#0x340]  -> 字面量在 0x02151EE8+8+0x340
lit=0x02151EE8+8+0x340
print("ldr ip,[pc,#0x340] 的字面量槽 = 0x%08X，镜像值 = 0x%08X，运行时值 = 0x%08X"
      % (lit, iw(lit), u32(iw(lit)) or 0))
target=u32(iw(lit))
print()
show(0x02151F00, 0x60, "svc #6 处理函数后半段（含功能码比较）")
if target:
    show(target, 0x50, "间接跳转目标")
