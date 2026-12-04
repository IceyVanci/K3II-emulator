import sys, collections
sys.path.insert(0,".")
from k3ii.engine.cpu import Cpu
from k3ii.engine import snapshot as S
img=open("_analysis/p0_image.bin","rb").read()
TB=0x409F8008; STR=0xF0
c,_=S.restore(img, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
def u32(a):
    try: return int.from_bytes(bytes(uc.mem_read(a,4)),"little")
    except Exception: return None
st=collections.Counter()
with_entry=[]
for n in range(120):
    a=TB+n*STR
    s=uc.mem_read(a+0x3B,1)[0]
    ent=u32(a+0x24); stk=u32(a+0x30)
    st[s]+=1
    if ent: with_entry.append((n,s,ent,stk))
print("state distribution over 120 slots:", dict(st))
print("slots with nonzero entry field: %d" % len(with_entry))
print("%4s %-6s %-12s %-8s" % ("slot","state","entry","stack"))
for n,s,ent,stk in with_entry:
    print("%4d 0x%-4X 0x%08X   %s" % (n,s,ent, ("0x%X"%stk) if stk else "-"))
