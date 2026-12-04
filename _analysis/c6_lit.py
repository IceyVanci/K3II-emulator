
import sys, struct
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
SIZE = len(img)
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
def w(a):
    if a < BASE or a+4 > BASE+SIZE: return None
    return struct.unpack_from("<I", img, a-BASE)[0]
def dis(start, n, label=""):
    print("--- %s %08X ---" % (label, start))
    out=[]
    for i in md.disasm(img[start-BASE: start-BASE+n*4], start):
        out.append("  %08X  %-8s %-8s %s" % (i.address, i.bytes.hex(), i.mnemonic, i.op_str))
        if len(out)>=n: break
    print("\n".join(out)); print()
    return out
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
SD = dict(S)
def str_at(a):
    for x,s in S:
        if x <= a < x+len(s): return s
    return None
def ldr_lit_sites(target):
    out=[]
    n=len(img)//4
    for k in range(n):
        a = BASE+k*4
        ww = struct.unpack_from("<I", img, k*4)[0]
        if (ww & 0x0F7F0000) == 0x051F0000:
            u = (ww >> 23) & 1
            imm = ww & 0xFFF
            pc = a+8
            t = (pc+imm) if u else (pc-imm)
            if t == target: out.append((a, ww))
    return out
print("== ldr-literal sites for 0x029DCFD4 (and +4/+8) ==")
for t in (0x029DCFD4, 0x029DCFD8, 0x029DCFDC):
    print("  %08X -> %s" % (t, " ".join("%08X"%a for a,_ in ldr_lit_sites(t))))
print()
def vtable_dump(addr, n=26, label=""):
    print("--- vtable? %s %08X ---" % (label, addr))
    for i in range(n):
        a = addr + i*4
        v = w(a)
        if v is None: break
        note = ""
        s = str_at(v)
        if s: note = '  "%s"' % s[:80]
        elif BASE <= v < BASE+SIZE:
            # maybe typeinfo: [0]=vptr [4]=name
            n1 = w(v+4)
            if n1 is not None:
                s2 = str_at(n1)
                if s2: note = '  typeinfo->name "%s"' % s2[:80]
        print("  %08X: %08X%s" % (a, v, note))
    print()
vtable_dump(0x02A656C0, 24, "around 02A656E4")
