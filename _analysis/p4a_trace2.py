
import sys, struct
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
import unicorn
from unicorn import arm_const as A
img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="strict", with_devices=True)
flag = {"on": False}
log = []
def h_trig(uc, addr, size, user):
    if addr == 0x0272CEF0: flag["on"] = True; log.append(("TRIG", cpu.ins, addr,0,0,0,0))
def h_t(uc, addr, size, user):
    if not flag["on"]: return
    log.append(("T", cpu.ins, addr, uc.reg_read(A.UC_ARM_REG_R0), uc.reg_read(A.UC_ARM_REG_LR), uc.reg_read(A.UC_ARM_REG_SP),0,0))
    if addr == 0x0272CEF4: flag["on"]=False; uc.emu_stop()
cpu.mu.hook_add(unicorn.UC_HOOK_CODE, h_trig, begin=0x0272CEF0, end=0x0272CEF0)
cpu.mu.hook_add(unicorn.UC_HOOK_CODE, h_t, begin=0x0212E91C, end=0x0212EB00)
cpu.mu.hook_add(unicorn.UC_HOOK_CODE, h_t, begin=0x02152000, end=0x02152050)
st = cpu.run(max_ins=716000)
print("stopped", st["instructions"], st["pc"], st["stop_reason"], "entries", len(log))
prev = None
for e in log:
    if e[0]=="TRIG":
        print("TRIGGER", e[1], hex(e[2])); continue
    print("  %7d %08X r0=%08X lr=%08X sp=%08X" % (e[1], e[2], e[3], e[4], e[5]))
