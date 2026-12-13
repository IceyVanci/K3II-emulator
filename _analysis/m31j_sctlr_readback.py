
import pathlib, sys
ROOT = pathlib.Path(r"F:\gfx100s-emulator\pentax")
sys.path.insert(0, str(ROOT))
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_C1_C0_2, UC_ARM_REG_PC
from k3ii.engine.cpu import Cpu
from k3ii.engine import secondcore as SC2
from k3ii.host import core2boot
img = (ROOT / "_analysis" / "p0_image.bin").read_bytes()
cpu = Cpu(img); cpu.timer_enable = False
val = core2boot.host_handoff(cpu)
print("handoff=0x%08X" % (val or 0))
sc = SC2.SecondCore(cpu, entry=core2boot.ENTRY, sp=0xC0008000, svc_entry="lr_pc")
uc = sc.uc
st = {"n": 0, "spin": 0, "del": False}
got = {}
def onc(u, address, size, user):
    st["n"] += 1
    if address == core2boot.SPIN_LD:
        st["spin"] += 1
        if not st["del"] and st["spin"] >= 2:
            u.mem_write(core2boot.HANDOFF, val.to_bytes(4, "little")); st["del"] = True
    if address == 0x020B4D44:
        got["r1_at_write"] = u.reg_read(1) & 0xFFFFFFFF
    if address == 0x020B4D48:
        got["sctlr_rb"] = u.reg_read(UC_ARM_REG_C1_C0_2) & 0xFFFFFFFF
    if st["n"] >= 20000:
        u.emu_stop()
uc.hook_add(UC_HOOK_CODE, onc)
sc.reset(); uc.reg_write(UC_ARM_REG_PC, core2boot.ENTRY); sc.pc = core2boot.ENTRY
while st["n"] < 20000:
    r = sc.run(max_ins=5000, timeout_s=30)
    if r["reason"] != "count" or r["guard"]:
        break
print("n=%d r1@0x020B4D44=0x%08X  SCTLR readback@0x020B4D48=%s"
      % (st["n"], got.get("r1_at_write", 0),
         ("0x%08X" % got["sctlr_rb"]) if "sctlr_rb" in got else "没到"))
