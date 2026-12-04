
import sys
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
def dis(start, n):
    out=[]
    for i in md.disasm(img[start-BASE: start-BASE+n*4], start):
        out.append("  %08X  %-8s %-8s %s" % (i.address, i.bytes.hex(), i.mnemonic, i.op_str))
        if len(out)>=n: break
    return "\n".join(out)
print("=== 0x022EC450 ===")
print(dis(0x022EC450, 16))
cpu = Cpu(img, mode="discovery", with_devices=True)
st = cpu.run(max_ins=6000000)
print("ins", st["instructions"], "stop", st["stop_reason"], "err", st["error"])
print("unhandled intno:", st["exceptions"]["unhandled"])
print("exc:", st["exceptions"]["counts"])
print("last journal:", [(r.kind, "0x%08X"%r.addr, r.region, r.reason) for r in cpu.journal.records[-4:]])
