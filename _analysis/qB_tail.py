
import sys
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
cpu = Cpu(img, mode="strict", with_devices=True)
st = cpu.run(max_ins=4000000)
tail = list(cpu.tail_pc)
print("stop", st["stop_reason"], "ins", st["instructions"], "tail", len(tail))
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
# 找出 tail 里第一次出现 0x0270BF38 之后的部分
idx = None
for i, a in enumerate(tail):
    if a == 0x0270BF38:
        idx = i
print("last occurrence index of 0x0270BF38:", idx)
start = idx if idx is not None else max(0, len(tail) - 90)
print("--- executed PCs from that point (address : instruction) ---")
for a in tail[start:]:
    off = a - BASE
    ins = img[off:off+4]
    txt = ""
    try:
        for i in md.disasm(ins, a):
            txt = "%s %s" % (i.mnemonic, i.op_str)
    except Exception:
        pass
    print("  %08X  %s" % (a, txt))
