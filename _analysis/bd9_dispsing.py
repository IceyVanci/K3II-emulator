
import sys, json
sys.path.insert(0,".")
from k3ii.engine import snapshot as S
IMG=open("_analysis/p0_image.bin","rb").read()
c,_=S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
def u32(a):
    try: return int.from_bytes(bytes(uc.mem_read(a,4)),"little")
    except Exception: return None
sing=json.load(open("_analysis/singletons.json"))
cand=[e for e in sing if 0x02710000<=int(e["getter"],16)<0x02730000 or 0x02660000<=int(e["getter"],16)<0x02680000]
print("display/LVS 区段的单例: %d"%len(cand))
for e in cand:
    g=int(e["getter"],16); o=int(e["obj"],16)
    f1=u32(o+0x1C); f2=u32(o+0x20); vt=u32(o)
    print("  getter 0x%08X obj 0x%08X vt=0x%08X [1C]=0x%08X [20]=0x%08X"%(g,o,vt or 0,f1 or 0,f2 or 0))
