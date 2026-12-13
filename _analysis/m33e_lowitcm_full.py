
import pathlib, sys
ROOT = pathlib.Path(r"F:\gfx100s-emulator\pentax")
sys.path.insert(0, str(ROOT))
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_PC
from k3ii.engine.cpu import Cpu
from k3ii.engine import secondcore as SC2
from k3ii.host import core2boot
img = (ROOT/"_analysis"/"p0_image.bin").read_bytes()
cpu = Cpu(img); cpu.timer_enable = False
value = core2boot.host_handoff(cpu)
sc = SC2.SecondCore(cpu, entry=core2boot.ENTRY, sp=0xC0008000, svc_entry="lr_pc")
uc = sc.uc
st = {"n":0,"spin":0,"del":False}
def onc(u,a,s,user):
    st["n"] += 1
    if a == core2boot.SPIN_LD:
        st["spin"] += 1
        if not st["del"] and st["spin"] >= 2:
            u.mem_write(core2boot.HANDOFF, value.to_bytes(4,"little")); st["del"]=True
    if st["n"] >= 200000: u.emu_stop()
uc.hook_add(UC_HOOK_CODE, onc)
sc.reset(); uc.reg_write(UC_ARM_REG_PC, core2boot.ENTRY); sc.pc = core2boot.ENTRY
while st["n"] < 200000:
    r = sc.run(max_ins=5000, timeout_s=30)
    if r["reason"] != "count" or r["guard"]: break
raw = bytes(uc.mem_read(0x3740, 0x220))
import capstone
md = capstone.Cs(capstone.CS_ARCH_ARM, capstone.CS_MODE_ARM)
for ins in md.disasm(raw, 0x3740):
    print("0x%04X  %-8s %s %s" % (ins.address, ins.bytes.hex(), ins.mnemonic, ins.op_str))
print("--- ITCM 表 0x37AC ---")
tbl = bytes(uc.mem_read(0x37AC, 0x60))
for i in range(0, 0x60, 4):
    print("  [0x%03X] = 0x%08X" % (0x37AC+i, int.from_bytes(tbl[i:i+4], "little")))
print("--- 0x38F8 一带 ---")
for ins in md.disasm(bytes(uc.mem_read(0x38E0, 0x80)), 0x38E0):
    print("0x%04X  %-8s %s %s" % (ins.address, ins.bytes.hex(), ins.mnemonic, ins.op_str))