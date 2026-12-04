
import sys, struct
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000; SIZE = len(img)
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
def w(a):
    if a < BASE or a+4 > BASE+SIZE: return None
    return struct.unpack_from("<I", img, a-BASE)[0]
def strings(minlen=5):
    out=[]; i=0; cur=None
    while i < SIZE:
        c = img[i]
        if 0x20 <= c < 0x7F:
            if cur is None: cur=[BASE+i,[]]
            cur[1].append(chr(c))
        else:
            if cur is not None:
                s="".join(cur[1])
                if len(s)>=minlen: out.append((cur[0],s))
                cur=None
        i+=1
    return out
S = strings(5)
def str_at(a):
    for x,s in S:
        if x <= a < x+len(s): return s
    return None
def fn_strings(start, maxins=900, label=""):
    refs=[]
    n=0
    for i in md.disasm(img[start-BASE: start-BASE+maxins*4], start):
        n+=1
        if i.mnemonic == "ldr" and "[pc," in i.op_str:
            try:
                tgt = int(i.op_str.split("#")[1].rstrip("]"), 0)
            except Exception:
                continue
            # capstone already resolves absolute for ldr [pc, #imm] -> actually op_str has "#0x..." absolute sometimes
            v = w(tgt)
            if v is not None:
                s = str_at(v)
                if s: refs.append((i.address, v, s))
                elif BASE <= v < BASE+SIZE:
                    s2 = str_at(v)
        if i.mnemonic in ("bx",) and i.op_str == "lr" and n > 2: break
        if i.mnemonic == "pop" and "pc" in i.op_str: break
        if i.mnemonic == "b": break
    print("=== %s %08X (%d ins) ===" % (label, start, n))
    for a,v,s in refs:
        print("   %08X -> %08X \"%s\"" % (a, v, s[:90]))
    if not refs: print("   (no string literals)")
    print()
    return refs
# vtable entries
ents = []
a = 0x02A656D0
while a < 0x02A65780:
    v = w(a)
    if v is None: break
    if not (BASE <= v < BASE+SIZE): break
    ents.append(v); a+=4
print("vtable 02A656C8 entries: %d" % len(ents))
for e in ents:
    fn_strings(e, 600, "vt")
