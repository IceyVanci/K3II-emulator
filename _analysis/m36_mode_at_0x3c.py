
import pathlib, sys
ROOT = pathlib.Path(r"F:\gfx100s-emulator\pentax")
sys.path.insert(0, str(ROOT))
from unicorn.arm_const import *
from unicorn import UC_HOOK_CODE, UC_HOOK_INTR
from k3ii.engine.cpu import Cpu
from k3ii.engine import secondcore as SC2
from k3ii.host import core2boot
img = (ROOT/"_analysis"/"p0_image.bin").read_bytes()

def probe(svc_mode, max_ins, clear_xn=True):
    cpu = Cpu(img); cpu.timer_enable = False
    value = core2boot.host_handoff(cpu)
    sc = SC2.SecondCore(cpu, entry=core2boot.ENTRY, sp=0xC0008000, svc_entry="lr_pc")
    uc = sc.uc
    st = {"n":0,"spin":0,"del":False,"hits":[],"svc":0,"patched":False,"waits":0}
    def onc(u,a,s,user):
        st["n"] += 1
        if a == core2boot.SPIN_LD:
            st["spin"] += 1
            if not st["del"] and st["spin"] >= 2:
                u.mem_write(core2boot.HANDOFF, value.to_bytes(4,"little")); st["del"]=True
        if clear_xn and a == 0x020B4D48 and not st["patched"]:
            e0 = int.from_bytes(bytes(u.mem_read(0x40000000,4)),"little")
            u.mem_write(0x40000000, (e0 & ~0x10).to_bytes(4,"little")); st["patched"]=True
        if svc_mode=="firmware" and a in (0x381C,0x3834):
            u.reg_write(UC_ARM_REG_CPSR, u.reg_read(UC_ARM_REG_CPSR)|0x40000000)
            u.reg_write(UC_ARM_REG_PC, a+4); st["waits"] += 1
        if a == 0x3C and len(st["hits"]) < 3:
            st["hits"].append((st["n"], u.reg_read(UC_ARM_REG_CPSR)&0xFFFFFFFF))
        if st["n"] >= max_ins: u.emu_stop()
    def oni(u,intno,user):
        if svc_mode=="firmware" and intno==2:
            u.reg_write(UC_ARM_REG_PC, 0x08); st["svc"] += 1
    uc.hook_add(UC_HOOK_CODE, onc); uc.hook_add(UC_HOOK_INTR, oni)
    sc.reset(); uc.reg_write(UC_ARM_REG_PC, core2boot.ENTRY); sc.pc = core2boot.ENTRY
    while st["n"] < max_ins:
        r = sc.run(max_ins=100000, timeout_s=60)
        if r["reason"] != "count" or r["guard"]: break
    print("mode=%-8s clear_xn=%-5s ins=%d 0x3C命中=%r waits=%d svc_redirect=%d final_pc=0x%08X unknown_intr=%r"
          % (svc_mode, clear_xn, st["n"], [(n, hex(c)) for n,c in st["hits"]], st["waits"], st["svc"],
             uc.reg_read(UC_ARM_REG_PC)&0xFFFFFFFF, getattr(sc,"unknown_intr",None)))
    return st

probe("direct", 470_000, clear_xn=False)
probe("direct", 470_000, clear_xn=True)
probe("firmware", 470_000, clear_xn=True)