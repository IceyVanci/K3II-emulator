from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
BASE=0x02000000
BIT=open("_analysis/p5_bitmap.bin","rb").read()
def ex(a):
    i=(a-BASE)>>2
    return bool(BIT[i>>3] & (1<<(i&7))) if 0<=i<len(BIT)*8 else False
img=open("_analysis/p0_image.bin","rb").read()
md=Cs(CS_ARCH_ARM, CS_MODE_ARM)
def runs(lo,hi):
    out=[];s=None;p=None
    for a in range(lo,hi,4):
        if ex(a):
            if s is None: s=a
            p=a
        else:
            if s is not None: out.append((s,p)); s=None
    if s is not None: out.append((s,p))
    return out
for lo,hi,label in [(0x0272F000,0x02732000,"isdio-str area"),(0x02731000,0x02738000,"SDIO info"),
                    (0x02739000,0x02744000,"27 39-44"),(0x02753000,0x02763000,"27 53-63"),
                    (0x02545000,0x02550000,"30018000 user"),(0x025C0000,0x025D0000,"0xD0014000 thunks")]:
    rs=runs(lo,hi)
    print("%s: %d runs, first 12:" % (label,len(rs)))
    for a,b in rs[:12]: print("    %08X..%08X  (%d words)" % (a,b,((b-a)>>2)+1))
print()
print("=== disasm first executed run in 0x02731000..0x02732000 ===")
rs=runs(0x02731000,0x02732000)
if rs:
    a,b=rs[0]; n=min(40,((b-a)>>2)+1)
    print("\n".join("  %08X  %-8s %-8s %s" % (i.address,i.bytes.hex(),i.mnemonic,i.op_str) for i in md.disasm(img[a-BASE:a-BASE+n*4],a)))
