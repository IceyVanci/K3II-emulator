import sys, collections
sys.path.insert(0,".")
import unicorn
from k3ii.engine.cpu import Cpu
from k3ii.engine import snapshot as S
img=open("_analysis/p0_image.bin","rb").read()
CH=0x40000
REGIONS=[0x02000000+i*CH for i in range((0x03000000-0x02000000)//CH)]
c,_=S.restore(img, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
cnt=collections.Counter()
for base in REGIONS:
    def mk(b):
        def on(ucx,a,s,u): cnt[b]+=1
        return on
    uc.hook_add(unicorn.UC_HOOK_CODE,mk(base),begin=base,end=base+CH-1)
spin=[0]
def onspin(ucx,a,s,u): spin[0]+=1
uc.hook_add(unicorn.UC_HOOK_CODE,onspin,begin=0x02120BFC,end=0x02120C10)
n0=len(c.journal.records)
done=0
while done<50_000_000:
    c._ic_pending(41); c._pending_irq=41
    c.resume(c.ins+500_000); done+=500_000
recs=c.journal.records[n0:]
print("50M with IRQ41 every 500k:")
print("  total code hits = %d" % sum(cnt.values()))
print("  spin-loop hits  = %d" % spin[0])
print("  journal records = %d" % len(recs))
dev=[r for r in recs if r.region not in ("irq","svc","UNMAPPED")]
print("  device accesses = %d" % len(dev))
for r in dev[:12]: print("     %s addr=0x%08X pc=0x%08X region=%s" % (r.kind,r.addr,r.pc,r.region))
print("  top regions:")
for b,v in cnt.most_common(8): print("     0x%08X  %d" % (b,v))
st=[uc.mem_read(0x409F8008+n*0xF0+0x3B,1)[0] for n in range(89)]
print("  states run=%d rdy=%d wait=%d dorm=%d" % (st.count(0),st.count(1),st.count(2),st.count(8)))
