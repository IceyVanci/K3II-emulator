import sys, collections
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
from k3ii.engine import snapshot as S
img=open("_analysis/p0_image.bin","rb").read()
LO=0x40A01808; N=210; ST=0x20
c,_=S.restore(img, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
for i in range(N):
    uc.mem_write(LO+i*ST+0x1C, (0xFFFFFFFF).to_bytes(4,"little"))
n0=len(c.journal.records)
c.router.track_sites=True
c.resume(c.ins+20_000_000)
recs=c.journal.records[n0:]
dev=[r for r in recs if r.region not in ("irq","svc","UNMAPPED")]
print("journal records during 20M after injection: %d (device: %d)" % (len(recs),len(dev)))
cnt=collections.Counter(r.region for r in dev)
print("by device: %s" % dict(cnt.most_common(12)))
print("sample device accesses:")
for r in dev[:15]: print("   %s addr=0x%08X pc=0x%08X region=%s" % (r.kind,r.addr,r.pc,r.region))
print("")
hits=[r for r in dev if 0x20A00000<=r.addr<0x20D00000]
print("accesses into the 0x20A00000 block: %d" % len(hits))
