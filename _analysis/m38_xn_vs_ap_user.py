
import pathlib, sys
ROOT = pathlib.Path(r"F:\gfx100s-emulator\pentax")
sys.path.insert(0, str(ROOT))
from unicorn import UC_HOOK_CODE, UC_HOOK_INTR
from unicorn.arm_const import UC_ARM_REG_CPSR, UC_ARM_REG_PC
from k3ii.engine.cpu import Cpu
from k3ii.engine import secondcore as SC2
from k3ii.host import core2boot
img = (ROOT/"_analysis"/"p0_image.bin").read_bytes()

def probe(tag, l1_value, max_ins=470_000):
    cpu = Cpu(img); cpu.timer_enable = False
    value = core2boot.host_handoff(cpu)
    sc = SC2.SecondCore(cpu, entry=core2boot.ENTRY, sp=0xC0008000, svc_entry="lr_pc")
    uc = sc.uc
    st = {"n":0,"spin":0,"del":False,"hits":[],"patched":False}
    def onc(u,a,s,user):
        st["n"] += 1
        if a == core2boot.SPIN_LD:
            st["spin"] += 1
            if not st["del"] and st["spin"] >= 2:
                u.mem_write(core2boot.HANDOFF, value.to_bytes(4,"little")); st["del"]=True
        if a == 0x020B4D48 and not st["patched"]:
            u.mem_write(0x40000000, l1_value.to_bytes(4,"little")); st["patched"]=True
        if a == 0x3C and len(st["hits"]) < 2:
            st["hits"].append((st["n"], u.reg_read(UC_ARM_REG_CPSR)&0xFFFFFFFF))
        if st["n"] >= max_ins: u.emu_stop()
    def oni(u,intno,user):
        if intno != 2: st.setdefault("intr",[]).append((intno, u.reg_read(UC_ARM_REG_PC)&0xFFFFFFFF))
    uc.hook_add(UC_HOOK_CODE, onc); uc.hook_add(UC_HOOK_INTR, oni)
    sc.reset(); uc.reg_write(UC_ARM_REG_PC, core2boot.ENTRY); sc.pc = core2boot.ENTRY
    while st["n"] < max_ins:
        r = sc.run(max_ins=100000, timeout_s=60)
        if r["reason"] != "count" or r["guard"]: break
    print("%-22s L1[0]=0x%08X 0x3C命中=%r 异常=%r final_pc=0x%08X"
          % (tag, l1_value, [(n,hex(c)) for n,c in st["hits"]], st.get("intr",[])[:2],
             uc.reg_read(UC_ARM_REG_PC)&0xFFFFFFFF))

# 0x912 = AP2 XN1 dom8；0x902 = AP2 XN0；0xD12 = AP3 XN1；0xD02 = AP3 XN0
probe("AP2 XN1 (原样)", 0x912)
probe("AP2 XN0", 0x902)
probe("AP3 XN1 (AP放开)", 0xD12)
probe("AP3 XN0", 0xD02)
