
import sys, struct
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
import unicorn
from unicorn import arm_const as A
img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="strict", with_devices=True)
flag = {"on": False}
pcs = {0x02151EE4:"msr cpsr_c,r3", 0x02151EE8:"after msr", 0x02151EF0:"core entry",
       0x02151F28:"neg path", 0x02151F9C:"bx handler", 0x0212E91C:"handler",
       0x0212E998:"before mrs", 0x0212E9A0:"after bl", 0x0212E9BC:"tst cpsr"}
def h_trig(uc, addr, size, user):
    if addr == 0x0272CEF0: flag["on"] = True
def h(uc, addr, size, user):
    if not flag["on"]: return
    if addr in pcs:
        c = uc.reg_read(A.UC_ARM_REG_CPSR); s = uc.reg_read(A.UC_ARM_REG_SPSR)
        print("  ins %6d pc %08X CPSR=%08X SPSR=%08X  (%s)" % (cpu.ins, addr, c, s, pcs[addr]))
    if addr == 0x0272CEF4: flag["on"]=False; uc.emu_stop()
cpu.mu.hook_add(unicorn.UC_HOOK_CODE, h_trig, begin=0x0272CEF0, end=0x0272CEF0)
for a in pcs: cpu.mu.hook_add(unicorn.UC_HOOK_CODE, h, begin=a, end=a)
st = cpu.run(max_ins=716000)
print("stop", st["instructions"], st["pc"], st["stop_reason"])
