
"""dkA: 从 CSwitchTestMode 的代码结构里自动抽取「开关 ID -> 名字」。

原理（本脚本实测出来的模式）：
    每项都是一段
        mov  r1, #<id>            ; 传给虚表槽 [+0x18]（= isChanged(id)）
        ...
        add  r3, pc, #<imm>       ; r3 = 名字串地址（PC 相对，ARM: PC = 指令地址 + 8）
        bl   <printf 族>
    所以「add r3, pc, #imm 的目标是名字串」+「同一段里 mov r1,#id」即可配对。
"""
import sys, os, struct, re
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
BASE = 0x02000000
here = os.path.dirname(os.path.abspath(__file__))
data = open(os.path.join(here, "p0_image.bin"), "rb").read()

def cstr(a, maxlen=32):
    o = a - BASE
    if not (0 <= o < len(data)):
        return None
    s = data[o:o+maxlen].split(b"\x00")[0]
    if not s or len(s) < 2 or len(s) > 24:
        return None
    if not all(0x20 <= c < 0x7F for c in s):
        return None
    return s.decode("ascii")

md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
START, END = 0x02850000, 0x02870000
ins = []
addr = START
while addr < END:
    ok = False
    for i in md.disasm(data[addr-BASE:addr-BASE+4], addr):
        ins.append((i.address, i.mnemonic, i.op_str))
        ok = True
    if not ok:
        ins.append((addr, ".word", "0"))
    addr += 4

# 1. 收集字符串引用
refs = []   # (idx, ins_addr, str)
for i, (a, m, o) in enumerate(ins):
    if m in ("add", "sub") and ", pc," in o:
        try:
            imm = int(o[o.rfind("#")+1:], 0)
        except Exception:
            continue
        tgt = a + 8 + imm if m == "add" else a + 8 - imm
        s = cstr(tgt)
        if s:
            refs.append((i, a, s))
print("字符串引用（add/sub pc）共", len(refs))

# 2. 对每个引用，向前找最近的 mov r1,#imm（同一段，最多 24 条），且中间没有别的 'mov r1'
pairs = []
for i, a, s in refs:
    sid = None
    for j in range(i, max(0, i-24), -1):
        aa, mm, oo = ins[j]
        if mm == "mov" and oo.startswith("r1, #"):
            try:
                sid = int(oo[oo.find("#")+1:], 0)
            except Exception:
                sid = None
            break
        if mm in ("bl", "blx") :
            break
    if sid is not None:
        pairs.append((a, sid, s))
print()
print("=== (指令地址, ID, 名字) ===")
for a, sid, s in pairs:
    print("%08X  id=0x%02X  %r" % (a, sid, s))
