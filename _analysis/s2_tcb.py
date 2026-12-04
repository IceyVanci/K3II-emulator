# -*- coding: utf-8 -*-
"""s2_tcb.py —— 从检查点恢复，扫描 TCB 表，找谁把 0x40A02B28 当作等待对象。"""
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,".")
from k3ii.engine import snapshot as S
IMG=open("_analysis/p0_image.bin","rb").read()
c,_=S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
def u32(a):
    try: return int.from_bytes(bytes(uc.mem_read(a,4)),"little")
    except Exception: return None
def u8(a):
    try: return bytes(uc.mem_read(a,1))[0]
    except Exception: return None
def u16(a):
    try: return int.from_bytes(bytes(uc.mem_read(a,2)),"little")
    except Exception: return None

TB=0x409F8008; STRIDE=0xF0
TARGET=0x40A02B28
print("== 扫描 TCB 表 0x%08X 步长 0x%X =="%(TB,STRIDE))
live=[]
for i in range(0,160):
    b=TB+i*STRIDE
    st=u8(b+0x3B)
    if st is None: continue
    if st==0: continue
    live.append((i,b,st,u32(b+0x4C),u32(b+0x40),u32(b+0x00),u32(b+0x04)))
print("非零状态 TCB 数: %d"%len(live))
for i,b,st,wo,vt,nx,pv in live:
    print("  TCB#%3d 0x%08X st=%d waitobj=0x%08X vt=0x%08X next=0x%08X prev=0x%08X"%(
        i,b,st,wo or 0,vt or 0,nx or 0,pv or 0))

print("\n== 各 TCB 的 waitobj(+0x4C) 汇总 ==")
import collections
cc=collections.Counter()
for i in range(0,160):
    b=TB+i*STRIDE
    wo=u32(b+0x4C)
    if wo: cc[wo]+=1
for k,v in cc.most_common(30): print("   0x%08X x%d"%(k,v))

print("\n== 谁等的正好是 0x%08X =="%TARGET)
for i in range(0,160):
    b=TB+i*STRIDE
    if u32(b+0x4C)==TARGET:
        print("   TCB#%d 0x%08X  status=%s"%(i,b,u8(b+0x3B)))

print("\n== 关键全局 0x40308000..0x40308200 ==")
for a in range(0x40308000,0x40308200,0x10):
    ws=[u32(a+i) for i in range(0,16,4)]
    print("  %08X  %s"%(a," ".join("--------" if w is None else "%08X"%w for w in ws)))

print("\n== TCB#68 (0x409FBFC8) 完整 dump ==")
b=TB+68*STRIDE
for off in range(0,0xF0,0x10):
    ws=[u32(b+off+i) for i in range(0,16,4)]
    print("  +%03X %08X  %s"%(off,b+off," ".join("--------" if w is None else "%08X"%w for w in ws)))
