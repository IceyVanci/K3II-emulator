# -*- coding: utf-8 -*-
"""s2_static.py —— BL 调用索引 + 内核原语调用者 + 中断注册表复核"""
import sys, struct, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,".")
from capstone import *
from k3ii.engine import snapshot as S

IMG=open("_analysis/p0_image.bin","rb").read(); BASE=0x02000000
N=len(IMG)//4
words=struct.unpack("<%dI"%N, IMG[:N*4])

# ---------- BL 索引 ----------
callers=collections.defaultdict(list)
for i,w in enumerate(words):
    if (w>>25)&0x7 != 0b101: continue
    if not ((w>>24)&1): continue
    imm=w&0xFFFFFF
    if imm & 0x800000: imm -= 0x1000000
    a=i*4+BASE
    tgt=(a+8+imm*4)&0xFFFFFFFF
    callers[tgt].append(a)
print("BL BL 站点 %d, 不同目标 %d"%(sum(len(v) for v in callers.values()), len(callers)))

# ---------- 关键原语调用者 ----------
print("\n===== 内核原语 BL 调用者 =====")
for t,lab in [(0x0213F068,"make-ready(TCB,flags)"),(0x0213F0C8,"make-ready+retcode"),
              (0x0213F138,"wake1"),(0x0213F3D8,"阻塞原语"),(0x0213F4EC,"队列入链"),
              (0x0213F02C,"链表初始化"),(0x0213EBA4,"唤醒API(tid,mask)"),
              (0x021365E0,"上下文切换"),(0x0212AB08,"阻塞返回点?")]:
    v=callers.get(t,[])
    print("  0x%08X %-22s 被 BL %d 次: %s"%(t,lab,len(v),[hex(x) for x in v[:14]]))

# ---------- 中断注册表 ----------
c,_=S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
def u32(a):
    try: return int.from_bytes(bytes(uc.mem_read(a,4)),"little")
    except Exception: return None
def u8(a):
    try: return bytes(uc.mem_read(a,1))[0]
    except Exception: return None
print("\n===== 0x403080F8..0x40308180 (中断/表注册区) =====")
for a in range(0x403080F8,0x40308180,0x10):
    ws=[u32(a+i) for i in range(0,16,4)]
    print("  %08X  %s"%(a," ".join("--------" if w is None else "%08X"%w for w in ws)))

TAB=u32(0x40308118); CNT=u32(0x40308114)
print("\n[0x40308118] = 0x%08X   [0x40308114] = 0x%08X"%(TAB or 0, CNT or 0))
if TAB:
    W=0x40
    print("\n中断表 0x%08X 逐项 (项宽 0x%X, 只列出任何字非零的项):"%(TAB,W))
    nz=0
    for i in range(0,256):
        b=TAB+i*W
        ws=[u32(b+k) for k in range(0,W,4)]
        if all((x or 0)==0 for x in ws): continue
        nz+=1
        if nz<=40:
            print("   irq%-3d @0x%08X  %s"%(i,b," ".join("%08X"%(x or 0) for x in ws)))
    print("   ...非空项合计 %d / 256"%nz)

T2=u32(0x40308110)
print("\n另一张表 [0x40308110] = 0x%08X"%(T2 or 0))
if T2:
    for row in range(0,0x80,0x10):
        ws=[u32(T2+row+k) for k in range(0,16,4)]
        print("   %08X  %s"%(T2+row," ".join("--------" if w is None else "%08X"%w for w in ws)))

print("\n===== 搜索「像中断表」的其它全局：扫 0x40300000..0x40310000 里指向 0x409Fxxxx 的字 =====")
hits=[]
for a in range(0x40300000,0x40310000,4):
    v=u32(a)
    if v and 0x409F0000<=v<0x40A00000:
        hits.append((a,v))
print("  共 %d 处:"%len(hits))
for a,v in hits[:40]: print("    [0x%08X] = 0x%08X"%(a,v))
