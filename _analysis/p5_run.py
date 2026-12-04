import sys, time
sys.path.insert(0, ".")
from unicorn import UC_HOOK_CODE
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()
t0=time.time()
cpu = Cpu(img, mode="discovery", with_devices=True)
print("build %.1fs" % (time.time()-t0))
N = int(sys.argv[1]) if len(sys.argv)>1 else 200000
BIT = bytearray(0x100F000//8)
t0=time.time()
def hooked(uc, address, size, user):
    i = (address - 0x02000000) >> 2
    if 0 <= i < (len(BIT)*8):
        BIT[i>>3] |= 1 << (i & 7)
cpu.mu.hook_add(UC_HOOK_CODE, hooked)
st = cpu.run(max_ins=N)
print("run %.1fs" % (time.time()-t0))
print({k:st[k] for k in ("instructions","pc","stop_reason","journal","device_writes","wfi","console_chars")})
print("console:", repr(st["console"][:300]))
print("distinct executed words:", sum(bin(b).count("1") for b in BIT))
print("hot_reads:", st["hot_reads"])
