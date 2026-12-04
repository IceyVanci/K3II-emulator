import sys
sys.path.insert(0,".")
from k3ii.engine.cpu import Cpu
from k3ii.engine import snapshot as S
img=open("_analysis/p0_image.bin","rb").read()
BASE=0x409F8008; STRIDE=0xF0
c,_=S.restore(img, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
def u32(a):
    try: return int.from_bytes(bytes(uc.mem_read(a,4)),"little")
    except Exception: return None
cnt=u32(0x403080C8); base=u32(0x403080CC)
print("registry: count=%d base=0x%08X" % (cnt,base))
entries=[]
for i in range(cnt):
    e=base+i*0x50
    entries.append((i+1,e,u32(e+8),u32(e+0x0C),u32(e+4),u32(e+0x28),u32(e+0x24)))
print("%3s %-12s %-6s %-12s %-10s %-6s" % ("#","entry","idx","driver obj","period","flag"))
for n,e,idx,dobj,cont,per,flag in entries:
    print("%3d 0x%08X %-6s %-12s %-10s %-6s" % (n,e,str(idx),"0x%08X"%dobj if dobj else "-",str(per) if per is not None else "-",str(flag)))
print("")
print("=== 27 个驱动线程 TCB+0x0C 与登记表的对应 ===")
dset={}
for n,e,idx,dobj,cont,per,flag in entries:
    if dobj: dset[dobj]=n
matched=0
for slot in range(1,29):
    tcb=BASE+slot*STRIDE
    obj=u32(tcb+0x0C)
    if not obj: continue
    hit=dset.get(obj) or dset.get(obj+0x10) or dset.get(obj-0x10)
    st=uc.mem_read(tcb+0x3B,1)[0]
    if hit: matched+=1
    print("  slot %2d tcb=0x%08X obj=0x%08X state=0x%02X -> registry #%s" % (slot,tcb,obj,st,hit or "-"))
print("matched %d" % matched)
