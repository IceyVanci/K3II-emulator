
import sys
sys.path.insert(0, ".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM

img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
print("== 0x0213EE60 ==")
off = 0x0213EE60 - BASE
for i in md.disasm(img[off:off+0x80], 0x0213EE60):
    print("  %08X  %-8s %s" % (i.address, i.mnemonic, i.op_str))

print()
for label, timer in (("baseline 4M", False), ("timer 20M", True)):
    cpu = Cpu(img, mode="strict", with_devices=True)
    if timer:
        cpu.timer_enable = True
    gate = []
    entry_ins = []
    def mk(cpu=cpu, gate=gate, entry_ins=entry_ins):
        def on_code(uc, address, size, user):
            if address == 0x02544CB8:
                gate.append(cpu.ins)
            if address == 0x022E7B38:
                entry_ins.append(cpu.ins)
        return on_code
    cpu.mu.hook_add(unicorn.UC_HOOK_CODE, mk())
    st = cpu.run(max_ins=4000000 if not timer else 20000000)
    def rd(a):
        try: return int.from_bytes(cpu.mu.mem_read(a, 4), "little")
        except Exception: return None
    print(label, "ins=%d stop=%s taken=%d" % (st["instructions"], st["stop_reason"], st["irq"]["taken"]))
    print("   INIT entry 0x022E7B38 executions:", entry_ins[:10], "count", len(entry_ins))
    print("   gate calls:", len(gate), "last", gate[-3:] if gate else None)
    print("   INIT TCB +0x00=0x%08X +0x04=0x%08X +0x08=0x%08X +0x10=0x%08X +0x50=0x%08X" % (
        rd(0x409F8008), rd(0x409F800C), rd(0x409F8010), rd(0x409F8018), rd(0x409F8058)))
