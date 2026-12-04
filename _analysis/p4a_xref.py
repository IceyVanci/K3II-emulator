
import struct, sys
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
N = len(img)//4
words = struct.unpack_from("<%dI"%N, img, 0)

def branchinfo(w):
    # ARM B/BL: bits 27-25 = 101
    if (w >> 25) & 7 == 5:
        cond = w >> 28
        if cond == 0xF: return None
        link = (w >> 24) & 1
        imm = w & 0xFFFFFF
        if imm & 0x800000: imm -= 0x1000000
        tgt = (BASE + 0 ) + 0  # placeholder
        return None
    return None

def btargets():
    out = {}
    for i,w in enumerate(words):
        if (w >> 25) & 7 == 5:
            cond = w >> 28
            if cond == 0xF: continue
            link = (w >> 24) & 1
            imm = w & 0xFFFFFF
            if imm & 0x800000: imm -= 0x1000000
            tgt = (BASE + i*4 + 8 + imm*4) & 0xFFFFFFFF
            out.setdefault(tgt, []).append((BASE+i*4, cond, link))
    return out

bt = btargets()
def report(name, addr):
    print("--- %s 0x%08X : BL/B sites ----" % (name, addr))
    lst = bt.get(addr, [])
    if not lst: print("   (none)")
    for a,cond,link in lst:
        print("   %08X  %s" % (a, "BL" if link else "B") + ("  cond=%X"%cond if cond!=0xE else ""))
    # literal appearances
    hits = [BASE+i*4 for i,w in enumerate(words) if w == addr]
    print("   literal words: %d  %s" % (len(hits), " ".join("%08X"%h for h in hits[:10])))

for nm,a in [("fill 0x026EFB3C",0x026EFB3C),("init0 0x026EFBD4",0x026EFBD4),
             ("accessor 0x026EFC28",0x026EFC28),("alloc 0x026EFC64",0x026EFC64),
             ("query 0x026EFCE4",0x026EFCE4),("toggle 0x026EFD54",0x026EFD54),
             ("getinfo 0x026EFD7C",0x026EFD7C),
             ("thunk 0x0232B338",0x0232B338),("svc 0x02544CB4",0x02544CB4),
             ("svc2 0x0272CED8",0x0272CED8)]:
    report(nm, a)
