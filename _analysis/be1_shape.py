
"""按 0x02714F54 期望的**精确形状**在全部已构造对象里找显示对象。

形状（来自 0x02714F54 反汇编）：
  [+0x1C] -> 子对象（首字是 rodata 虚表指针）
  [+0x20] -> 子对象（首字是 rodata 虚表指针）
  [+0x24] -> 同步对象（RAM 指针）
  [+0x44] -> 字节标志（会被置 1）
"""
import sys, struct
sys.path.insert(0,".")
from k3ii.engine import snapshot as S
IMG=open("_analysis/p0_image.bin","rb").read()
c,_=S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
LO,HI=0x40400000,0x40C80000
RAMLO,RAMHI=0x40000000,0x42000000
VTLO,VTHI=0x029E0000,0x02B00000
def u32(a):
    try: return int.from_bytes(bytes(uc.mem_read(a,4)),"little")
    except Exception: return None
cand=[]
step=0x10000
a=LO
while a<HI:
    try: b1=bytes(uc.mem_read(a+0x1C,step)); b2=bytes(uc.mem_read(a+0x20,step))
    except Exception:
        a+=step; continue
    for k in range(0,min(len(b1),len(b2))-4,4):
        v1=struct.unpack_from("<I",b1,k)[0]; v2=struct.unpack_from("<I",b2,k)[0]
        if RAMLO<=v1<RAMHI and RAMLO<=v2<RAMHI:
            cand.append(a+k)
    a+=step
print("同时满足 [+0x1C] 和 [+0x20] 都是 RAM 指针的候选: %d"%len(cand))
good=[]
for x in cand:
    s1=u32(x+0x1C); s2=u32(x+0x20); s3=u32(x+0x24)
    if not (s1 and s2 and s3): continue
    t1=u32(s1); t2=u32(s2)
    if not (t1 and t2): continue
    if VTLO<=(t1&~1)<VTHI and VTLO<=(t2&~1)<VTHI and RAMLO<=s3<RAMHI:
        good.append((x,s1,t1,s2,t2,s3))
print("精确形状命中: %d"%len(good))
for x,s1,t1,s2,t2,s3 in good[:20]:
    print("   X=0x%08X  [+1C]=0x%08X vt=0x%08X  [+20]=0x%08X vt=0x%08X  [+24]=0x%08X  byte[+44]=%s"%(
        x,s1,t1,s2,t2,s3, (u32(x+0x44) or 0)&0xFF))
