
import sys, collections, struct
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
import unicorn
from unicorn import arm_const as A

img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="strict", with_devices=True)
flag = {"on": False}
log = []
md_regs = (A.UC_ARM_REG_R0, A.UC_ARM_REG_R1, A.UC_ARM_REG_R2, A.UC_ARM_REG_R3,
           A.UC_ARM_REG_R4, A.UC_ARM_REG_R12, A.UC_ARM_REG_SP, A.UC_ARM_REG_LR)

def rd32(uc, a):
    try: return struct.unpack("<I", uc.mem_read(a,4))[0]
    except Exception: return None

def h_trig(uc, addr, size, user):
    if addr == 0x0272CEF0:
        flag["on"] = True
        log.append(("TRIGGER", cpu.ins, addr, 0,0,0,0,0,0,0))

def h_trace(uc, addr, size, user):
    if not flag["on"]: return
    vals = [uc.reg_read(r) for r in md_regs]
    log.append(("T", cpu.ins, addr, *vals))
    if addr == 0x0272CEF4:
        flag["on"] = False
        uc.emu_stop()

cpu.mu.hook_add(unicorn.UC_HOOK_CODE, h_trig, begin=0x0272CEF0, end=0x0272CEF0)
cpu.mu.hook_add(unicorn.UC_HOOK_CODE, h_trace, begin=0x02151EC0, end=0x02152010)
st = cpu.run(max_ins=716000)
print("stopped:", st["instructions"], st["pc"], st["stop_reason"])
print("trace entries:", len(log))
for e in log:
    if e[0] == "TRIGGER":
        print("== trigger ins=%d pc=%08X" % (e[1], e[2]))
        continue
    _, ins, pc, r0,r1,r2,r3,r4,ip,sp,lr = e
    print("  %7d %08X r0=%08X r1=%08X r2=%08X r3=%08X r4=%08X ip=%08X sp=%08X lr=%08X" % (ins,pc,r0,r1,r2,r3,r4,ip,sp,lr))
