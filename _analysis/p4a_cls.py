
import sys, struct
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
import unicorn
from unicorn import arm_const as A
img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="strict", with_devices=True)
def rd32(uc, a):
    try: return struct.unpack("<I", uc.mem_read(a,4))[0]
    except Exception: return None
done = {"n": 0}
def h(uc, addr, size, user):
    if done["n"]: return
    r0 = uc.reg_read(A.UC_ARM_REG_R0)
    blk = [rd32(uc, r0+4*i) for i in range(4)]
    if blk[0] == 2 and blk[1] == 0x3C:
        done["n"] = 1
        print("args block @ %08X = %s" % (r0, " ".join("%08X"%w for w in blk)))
        print("out slot @ %08X initially = %08X" % (blk[2], rd32(uc, blk[2])))
        base = 0x404A45AC
        for i in range(6):
            d = base + 20*i
            ws = [rd32(uc, d+4*k) for k in range(5)]
            print("  class %d @ %08X: %s   -> region id = %d" % (i, d, " ".join("%08X"%w for w in ws), ws[3]))
        print("  r4 at SVC = %08X (= base + %d)" % (uc.reg_read(A.UC_ARM_REG_R4), uc.reg_read(A.UC_ARM_REG_R4)-base))
cpu.mu.hook_add(unicorn.UC_HOOK_CODE, h, begin=0x02544CB8, end=0x02544CB8)
st = cpu.run(max_ins=714200)
print("stop", st["instructions"], st["stop_reason"])
