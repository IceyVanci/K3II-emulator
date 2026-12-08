
import os, sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
for p in (ROOT,HERE):
    if p not in sys.path: sys.path.insert(0,p)
import profiles
IMG=open(os.path.join(HERE,"p0_image.bin"),"rb").read(); BASE=0x02000000
def iw(a): return struct.unpack_from("<I", IMG, a-BASE)[0]
cpu,_=profiles.build("P-resume"); mu=cpu.mu
def u32(a):
    try: return int.from_bytes(bytes(mu.mem_read(a,4)),"little")
    except Exception: return None
for slot,label in ((0x02152268,"bx r2 的目标字面量槽"),(0x02152040,"lr 返回标签字面量槽"),
                   (0x02152230,"前一处 0x40308320 槽")):
    v=iw(slot); print("%-24s 槽 0x%08X 镜像=0x%08X 运行时[镜像值]=0x%08X" % (label, slot, v, u32(v) or 0))
