
import sys, struct, re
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
PAT = re.compile(r"\[pc, #(-?0x[0-9a-fA-F]+)\]")
def fn_refs(start, maxins=900):
    refs=[]
    n=0
    for i in md.disasm(img[start-BASE: start-BASE+maxins*4], start):
        n+=1
        m = PAT.search(i.op_str)
        if m:
            imm = int(m.group(1), 16) if not m.group(1).startswith("-") else -int(m.group(1)[3:],16)
            tgt = i.address + 8 + imm
            v = w(tgt)
            if v is not None:
                refs.append((i.address, tgt, v, str_at(v)))
        if i.mnemonic == "bx" and i.op_str == "lr" and n > 2: break
        if i.mnemonic == "pop" and "pc" in i.op_str: break
        if i.mnemonic == "b": break
    return n, refs
for e in (0x0256D9DC, 0x0256DC14, 0x0256EA84, 0x0256EF00 if False else 0x0256EE54):
    n, refs = fn_refs(e, 700)
    print("=== %08X (%d ins) ===" % (e, n))
    for a,t,v,s in refs:
        print("   %08X lit@%08X = %08X %s" % (a, t, v, ('"%s"' % s[:90]) if s else ""))
    print()
# also whole-file scan: which functions reference the string at 0x029DCF90?
print("== functions referencing 0x029DCF90 ==")
import struct as st
n=len(img)//4
hits=[]
for k in range(n):
    a=BASE+k*4; ww=st.unpack_from("<I",img,k*4)[0]
    if (ww & 0x0F7F0000)==0x051F0000:
        u=(ww>>23)&1; imm=ww&0xFFF; pc=a+8
        t=(pc+imm) if u else (pc-imm)
        if t in (0x029DCF90,0x029DCF4C,0x029DCF08):
            hits.append((a,t))
for a,t in hits: print("  %08X -> lit %08X" % (a,t))
