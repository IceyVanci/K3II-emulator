
import sys
sys.path.insert(0,".")
from capstone import *
from k3ii.engine.cpu import Cpu
from k3ii.engine import snapshot as S
img=open("_analysis/p0_image.bin","rb").read()
c,_=S.restore(img, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
def u32(x):
    try: return int.from_bytes(bytes(uc.mem_read(x,4)),"little")
    except Exception: return None
def nm(x):
    try: b=bytes(uc.mem_read(x,8))
    except Exception: return None
    return "".join(chr(v) if 32<=v<127 else ("." if v else "") for v in b)

SIG=0x0213F138
lo,hi=0x40000000,0x40C00000
sig=SIG.to_bytes(4,"little")
hits=[]; a=lo
while a<hi:
    try: chunk=bytes(uc.mem_read(a,0x10000))
    except Exception: a+=0x10000; continue
    i=chunk.find(sig)
    while i>=0:
        hits.append(a+i); i=chunk.find(sig,i+1)
    a+=0x10000
print("签名命中总数:", len(hits))

rows=[]
for x in hits:
    t=x-0x78
    rows.append((t, u32(t+8), u32(t+0x0C), u32(t+0x24), nm(t+0x1C)))
ids=[r[1] for r in rows if r[1] is not None]
print("id 范围: %d .. %d, 共 %d" % (min(ids), max(ids), len(ids)))
entries={}
for r in rows:
    entries[r[3]]=entries.get(r[3],0)+1
print("+0x24（入口）分布:")
for k,v in sorted(entries.items(), key=lambda kv:-kv[1])[:8]:
    print("   0x%08X  %d 个" % (k,v))
named=[r for r in rows if r[4] and r[4][0].isalpha()]
print()
print("有名字的: ", [(r[1],r[4],hex(r[3])) for r in named])
other=[r for r in rows if r[3]!=0x0270C1DC and (not r[4] or not r[4][0].isalpha())]
print("入口不是模板值、又没有名字的:", len(other))
for r in other[:10]:
    print("   TCB=%08X id=%s +0x0C=%s +0x24=%s name=%r" % (
        r[0], r[1], hex(r[2]) if r[2] else "-", hex(r[3]) if r[3] else "-", r[4]))

print()
md=Cs(CS_ARCH_ARM,CS_MODE_ARM); BASE=0x02000000
print("=== 模板入口 0x0270C1DC 处 ===")
for i in md.disasm(img[0x0270C1DC-BASE:0x0270C1DC-BASE+0x30], 0x0270C1DC):
    print("  %08X  %-8s %s" % (i.address, i.mnemonic, i.op_str))
