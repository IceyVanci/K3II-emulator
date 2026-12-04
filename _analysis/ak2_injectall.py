import sys, collections
sys.path.insert(0,".")
import unicorn
from k3ii.engine.cpu import Cpu
from k3ii.engine import snapshot as S
img=open("_analysis/p0_image.bin","rb").read()
TB=0x409F8008; STR=0xF0; LO=0x40A01808; N=210; ST=0x20
def run(inject):
    c,_=S.restore(img, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
    uc=c.mu
    if inject:
        for i in range(N):
            uc.mem_write(LO+i*ST+0x1C, (0xFFFFFFFF).to_bytes(4,"little"))
    pcs=set()
    def onc(ucx,addr,s,u): pcs.add(addr)
    h=uc.hook_add(unicorn.UC_HOOK_CODE,onc)
    c.resume(c.ins+20_000_000)
    uc.hook_del(h)
    st=[uc.mem_read(TB+n*STR+0x3B,1)[0] for n in range(89)]
    return pcs, st
b,_=run(False)
w,st=run(True)
new=sorted(w-b)
print("baseline PCs=%d injected PCs=%d new=%d" % (len(b),len(w),len(new)))
print("task states after injection: running=%d ready=%d waiting=%d dormant=%d" % (st.count(0),st.count(1),st.count(2),st.count(8)))
pg=collections.Counter(p>>12 for p in new)
print("new PCs by 4KB page (top12): %s" % {("0x%08X"%(k<<12)):v for k,v in pg.most_common(12)})
print("first 25 new PCs: %s" % [hex(p) for p in new[:25]])
