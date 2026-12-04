
import sys, json
sys.path.insert(0,".")
from k3ii.engine import snapshot as S
IMG=open("_analysis/p0_image.bin","rb").read()
d=json.load(open("_analysis/_bbP_pages.json"))
pages=d["pages"]; LO=d["lo"]
def exec_page(a):
    if not (LO<=a<LO+len(pages)*4096): return None
    return pages[(a-LO)>>12]
c,_=S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
def u32(a):
    try: return int.from_bytes(bytes(uc.mem_read(a,4)),"little")
    except Exception: return None
def u8(a):
    try: return int.from_bytes(bytes(uc.mem_read(a,1)),"little")
    except Exception: return None
TB=0x409F8008; STR=0xF0
never=[]; ran=[]
for n in range(96):
    a=TB+n*STR
    ent=u32(a+0x24)
    if not ent: continue
    st=u8(a+0x3B); obj=u32(a+0x0C)
    vt=u32(obj) if obj else None
    main=u32(vt+8) if vt else None
    h=exec_page(main) if main else None
    if h is None: never.append((n,st,main,ent,"no-main"))
    elif h==0: never.append((n,st,main,ent,"page-never-executed"))
    else: ran.append((n,st,main,h))
print("tasks whose main page NEVER executed: %d"%len(never))
for n,st,main,ent,why in never:
    print("  slot %2d st=%2d main=0x%08X entry=0x%08X  %s"%(n,st,main or 0,ent,why))
print("")
print("tasks whose main page executed: %d"%len(ran))
