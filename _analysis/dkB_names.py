
"""dkB: 放宽搜索窗口，抽取「开关 ID -> 名字」；同时列出全部字符串引用。"""
import sys, os, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
BASE = 0x02000000
here = os.path.dirname(os.path.abspath(__file__))
data = open(os.path.join(here, "p0_image.bin"), "rb").read()
def cstr(a, maxlen=24):
    o = a - BASE
    if not (0 <= o < len(data)): return None
    s = data[o:o+maxlen].split(b"\x00")[0]
    if not s or not (2 <= len(s) <= 20): return None
    if not all(0x20 <= c < 0x7f for c in s): return None
    return s.decode("ascii")
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
START, END = 0x02850000, 0x02870000
ins = []
a = START
while a < END:
    ok = False
    for i in md.disasm(data[a-BASE:a-BASE+4], a):
        ins.append((i.address, i.mnemonic, i.op_str)); ok = True
    if not ok: ins.append((a, ".word", "0"))
    a += 4
refs = []
for i,(ad,m,o) in enumerate(ins):
    if m in ("add","sub") and ", pc," in o:
        try: imm = int(o[o.rfind("#")+1:], 0)
        except Exception: continue
        tgt = ad + 8 + (imm if m=="add" else -imm)
        s = cstr(tgt)
        if s: refs.append((i, ad, s, tgt))
print("字符串引用共", len(refs))
print()
print("=== 全部字符串引用（地址, 串地址, 串）===")
for i, ad, s, tgt in refs:
    print("%08X -> %08X  %r" % (ad, tgt, s))
print()
print("=== 向前 30 条内最近 mov r1,#imm ===")
seen = {}
for i, ad, s, tgt in refs:
    sid = None
    for j in range(i-1, max(0,i-30), -1):
        aa, mm, oo = ins[j]
        if mm == "mov" and oo.startswith("r1, #"):
            try: sid = int(oo[oo.find("#")+1:], 0)
            except Exception: pass
            break
    if sid is not None:
        print("%08X  id=0x%02X  %r  (name@%08X)" % (ad, sid, s, tgt))
        seen.setdefault(sid, []).append(s)
