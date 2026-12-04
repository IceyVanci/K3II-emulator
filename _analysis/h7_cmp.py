
import sys, struct
sys.path.insert(0,".")
from k3ii.engine.cpu import Cpu
from k3ii.engine import snapshot as S
img=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000

# 1) 在镜像里找 0x409F8008 / 0x409F8000 的字面量
for target in (0x409F8008, 0x409F8000, 0x409F6820):
    hits=[]
    b=struct.pack("<I", target)
    i=img.find(b)
    while i>=0 and len(hits)<12:
        hits.append(BASE+i); i=img.find(b, i+1)
    print("字面量 0x%08X 出现在: %s" % (target, [hex(h) for h in hits]))

c,_=S.restore(img, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
def u32(a):
    try: return int.from_bytes(bytes(uc.mem_read(a,4)),"little")
    except Exception: return None
A=0x409F8008; B=A+0xF0
print()
print("INIT(0x%08X) 与 EMTsk(0x%08X) 逐字段对照" % (A,B))
print("%-6s %-10s %-10s" % ("off","INIT","EMTsk"))
for off in range(0,0xF0,4):
    va=u32(A+off); vb=u32(B+off)
    mark=""
    if va!=vb: mark="   <<<"
    print("+0x%02X  %-10s %-10s%s" % (off,
        "%08X"%va if va is not None else "----",
        "%08X"%vb if vb is not None else "----", mark))
