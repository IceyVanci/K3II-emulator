
import sys, time
sys.path.insert(0, ".")
import unicorn
from unicorn import UC_HOOK_MEM_WRITE, UC_MEM_WRITE
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()
c = Cpu(img, mode="strict", with_devices=True)
c.timer_enable = True
E3F = 0x409F80F8 + 0x3F
st = {"poked": False}
def on_w(uc, access, address, size, value, user):
    if not st["poked"] and address == 0x409F8043 and size == 1 and value == 8 and c.ins > 1_000_000_000:
        st["poked"] = True
        try:
            uc.mem_write(E3F, bytes([3]))
        except Exception as e:
            print("poke failed", e)
        print("POKED EMTsk+0x3F = 3 at ins=%d" % c.ins, flush=True)
c.mu.hook_add(UC_HOOK_MEM_WRITE, on_w)
t0 = time.time()
s = c.run(max_ins=1_300_000_000)
print("elapsed %.1fs ins=%d stop=%s poked=%s" % (time.time()-t0, s["instructions"], s["stop_reason"], st["poked"]))
def rdb(a):
    try: return int.from_bytes(c.mu.mem_read(a,1),"little")
    except Exception: return None
print("EMTsk state=0x%02X  +0x3F=0x%02X" % (rdb(0x409F80F8+0x3B), rdb(E3F)))
print("per-cpu cur=0x%08X" % (int.from_bytes(c.mu.mem_read(0x409F6820,4),"little") if True else 0))
print("console=%d" % s["console_chars"])
