import sys, time, collections, json
sys.path.insert(0, ".")
from unicorn import UC_HOOK_CODE
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000; SIZE=0x100F000
cpu = Cpu(img, mode="discovery", with_devices=True)
BIT = bytearray(SIZE//8)
def hooked(uc, address, size, user):
    i = (address - BASE) >> 2
    if 0 <= i < (len(BIT)*8): BIT[i>>3] |= 1 << (i & 7)
cpu.mu.hook_add(UC_HOOK_CODE, hooked)
t0=time.time()
st = cpu.run(max_ins=4000000)
print("run %.1fs" % (time.time()-t0))
print(json.dumps({k:st[k] for k in ("instructions","pc","stop_reason","journal","device_writes","wfi","console_chars","exceptions","irq")}, ensure_ascii=False))
print("console:", repr(st["console"][:600]))
exec_words = sum(bin(b).count("1") for b in BIT)
print("distinct executed instruction words:", exec_words)
open("_analysis/p5_bitmap.bin","wb").write(bytes(BIT))
# executed pages
pages=set()
for k,b in enumerate(BIT):
    if b:
        for j in range(8):
            if b & (1<<j): pages.add((BASE + ((k*8+j)<<2)) & ~0xFFF)
print("executed pages:", len(pages))
pv=sorted(pages)
# page range histogram (coalesce)
runs=[]; s=pv[0]; p=pv[0]
for x in pv[1:]:
    if x==p+0x1000: p=x; continue
    runs.append((s,p)); s=x; p=x
runs.append((s,p))
print("page runs:", len(runs))
for a,b in runs: print("   %08X..%08X  (%d pages)" % (a,b,((b-a)>>12)+1))
# journal by region
jr=collections.Counter()
for rec in cpu.journal.records:
    a=int(rec.addr,0) if isinstance(rec.addr,str) else rec.addr
    jr["%08X"%(a & 0xFFF00000)]+=1
print("\njournal top addr-blocks:")
for k,v in jr.most_common(20): print("   %s x%d" % (k,v))
json.dump([[k,v] for k,v in jr.most_common(60)], open("_analysis/p5_journal_blocks.json","w"))
