
"""dkC: 找引用 SMD/AFMD/POS 等后段字符串的代码点（先字扫描再反汇编上下文）。"""
import sys, os, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
BASE = 0x02000000
here = os.path.dirname(os.path.abspath(__file__))
data = open(os.path.join(here, "p0_image.bin"), "rb").read()
def rd32(a):
    o = a - BASE
    return struct.unpack_from("<I", data, o)[0] if 0 <= o <= len(data)-4 else None

targets = {0x0285FD10:"AFMD:0-M", 0x0285FD1C:"AFMD:1-A", 0x0285FD28:"SMD:0-M",
           0x0285FD30:"SMD:1-S", 0x0285FCD0:"MODE:%02X-", 0x0285FCA8:"POS:%02X-"}
print("=== 指向这些串的 4 字节单元 ===")
for off in range(0, len(data)-4, 4):
    v = struct.unpack_from("<I", data, off)[0]
    if v in targets:
        print("%08X -> %08X %s" % (off+BASE, v, targets[v]))

print()
print("=== 也找 add/sub pc 直接引用 ===")
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
a = 0x0285F900
while a < 0x02862000:
    for i in md.disasm(data[a-BASE:a-BASE+4], a):
        if i.mnemonic in ("add","sub") and ", pc," in i.op_str:
            try: imm = int(i.op_str[i.op_str.rfind("#")+1:], 0)
            except Exception: continue
            t = i.address + 8 + (imm if i.mnemonic=="add" else -imm)
            if t in targets: print("%08X -> %08X %s" % (i.address, t, targets[t]))
    a += 4
