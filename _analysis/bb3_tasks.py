
import sys, collections, struct
sys.path.insert(0,".")
from k3ii.engine import snapshot as S
img=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
c,_=S.restore(img, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
TB=0x409F8008; STR=0xF0
def u32(a):
    try: return int.from_bytes(bytes(uc.mem_read(a,4)),"little")
    except Exception: return None
def u8(a):
    try: return int.from_bytes(bytes(uc.mem_read(a,1)),"little")
    except Exception: return None
def rdstr(a,n=24):
    try: b=bytes(uc.mem_read(a,n))
    except Exception: return ""
    s="".join(chr(x) if 32<=x<127 else "." for x in b)
    return s
REG={
 "app/UI":(0x02430000,0x02480000),
 "LVS":(0x02660000,0x02680000),
 "display":(0x02710000,0x02720000),
 "console":(0x02700000,0x02710000),
 "code-main":(0x02000000,0x020D0000),
 "code-mid":(0x020E0000,0x02200000),
 "kernel":(0x02100000,0x02200000),
 "code-hi":(0x02200000,0x02600000),
 "misc26":(0x02600000,0x02700000),
 "misc27":(0x02720000,0x02800000),
 "rest":(0x02800000,0x03000000),
}
def region(v):
    if v is None: return "none"
    for k,(lo,hi) in REG.items():
        if lo<=v<hi: return k
    return "other"
rows=[]
for n in range(96):
    a=TB+n*STR
    ent=u32(a+0x24)
    if not ent: continue
    st=u8(a+0x3B); obj=u32(a+0x0C); fl=u32(a+0x50)
    vt=u32(obj) if obj else None
    main=u32(vt+8) if vt else None
    dsc=rdstr(a+0x40,20)
    rows.append((n,ent,st,obj,vt,main,dsc,fl))
print("configured slots: %d"%len(rows))
cnt=collections.Counter(region(r[5]) for r in rows)
print("main address region histogram:")
for k,v in cnt.most_common(): print("   %-10s %d"%(k,v))
print("")
print("%4s %-10s %2s %-10s %-11s %-11s %-26s %s"%("slot","entry","st","obj","vtable","main","descriptor","flags"))
for n,ent,st,obj,vt,main,dsc,fl in rows:
    if region(main) in ("app/UI","rest","misc27","misc26","code-hi"):
        print("%4d 0x%08X %2s 0x%08X 0x%08X 0x%08X %-26s 0x%08X"%(n,ent,st,obj or 0,vt or 0,main or 0,dsc,fl or 0))
print("")
print("--- all slots compact ---")
for n,ent,st,obj,vt,main,dsc,fl in rows:
    print("%4d ent=0x%08X st=%2s main=0x%08X %-10s %s"%(n,ent,st,main or 0,region(main),dsc))
