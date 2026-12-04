
import sys
sys.path.insert(0, ".")
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM

img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
N = len(img)

blmap = {}
for off in range(0, N - 4, 4):
    w = int.from_bytes(img[off:off+4], "little")
    if (w & 0xFF000000) != 0xEB000000:
        continue
    d = w & 0xFFFFFF
    if d & 0x800000:
        d -= 0x1000000
    a = BASE + off
    blmap[a] = (a + 8 + d*4) & 0xFFFFFFFF

cpu = Cpu(img, mode="strict", with_devices=True)
st = cpu.run(max_ins=4000000)
sp = cpu.mu.reg_read(UC_ARM_REG_SP)
cpsr = cpu.mu.reg_read(UC_ARM_REG_CPSR)
lr = cpu.mu.reg_read(UC_ARM_REG_LR)
pc = cpu.mu.reg_read(UC_ARM_REG_PC)
print("stop %s ins=%d pc=0x%08X sp=0x%08X lr=0x%08X cpsr=0x%08X" % (
    st["stop_reason"], st["instructions"], pc, sp, lr, cpsr))

def rd(a):
    try: return int.from_bytes(cpu.mu.mem_read(a, 4), "little")
    except Exception: return None

print()
print("stack unwind candidates (word whose prev word is a BL):")
chain = []
for a in range(sp, sp + 0x400, 4):
    v = rd(a)
    if v is None: break
    if v in blmap:            # 返回地址 = BL 的下一条
        site = v - 4
        if site in blmap:
            chain.append((a, v, blmap[site]))
for a, v, t in chain:
    print("   [sp+0x%03X] = 0x%08X  <- return from bl to 0x%08X" % (a - sp, v, t))
print("n chain:", len(chain))
print()
print("nearest return addr before sp (lr):", hex(lr), "site ok:", (lr-4) in blmap)
