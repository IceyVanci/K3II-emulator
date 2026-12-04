
import sys, time
sys.path.insert(0, ".")
import unicorn
from unicorn import UC_MEM_WRITE, UC_HOOK_MEM_WRITE
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
N = len(img)
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
print("== 0x02136530 .. 0x021365B0 ==")
off = 0x02136530 - BASE
for i in md.disasm(img[off:off+0x80], 0x02136530):
    print("  %08X  %-8s %s" % (i.address, i.mnemonic, i.op_str))

blset = {}
for o in range(0, N - 4, 4):
    w = int.from_bytes(img[o:o+4], "little")
    op = w & 0x0F000000
    if op not in (0x0B000000, 0x0A000000):
        continue
    d = w & 0xFFFFFF
    if d & 0x800000: d -= 0x1000000
    a = BASE + o
    blset[a] = ((a + 8) + d*4) & 0xFFFFFFFF

c = Cpu(img, mode="strict", with_devices=True)
c.timer_enable = True
hit = {"v": False}
def rd(uc, a):
    try: return int.from_bytes(uc.mem_read(a, 4), "little")
    except Exception: return None
def on_w(uc, access, address, size, value, user):
    if not hit["v"] and 0x409F8040 <= address < 0x409F8048 and size == 1 \
       and address == 0x409F8043 and value == 8 and c.ins > 1_000_000_000:
        hit["v"] = True
        sp = uc.reg_read(UC_ARM_REG_SP)
        print()
        print("SUSPEND at ins=%d pc=0x%08X sp=0x%08X" % (c.ins, uc.reg_read(UC_ARM_REG_PC), sp))
        n = 0
        for k in range(0, 0x400, 4):
            v = rd(uc, sp + k)
            if v is None: break
            if (v - 4) in blset:
                print("   [sp+0x%03X] ret 0x%08X <- 0x%08X -> 0x%08X" % (k, v, v-4, blset[v-4]))
                n += 1
                if n > 14: break
        uc.emu_stop()
c.mu.hook_add(UC_HOOK_MEM_WRITE, on_w)
t0 = time.time()
s = c.run(max_ins=2_000_000_000)
print("elapsed %.1fs ins=%d stop=%s hit=%s" % (time.time()-t0, s["instructions"], s["stop_reason"], hit["v"]))
