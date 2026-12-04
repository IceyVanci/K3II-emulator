import sys, struct
sys.path.insert(0,".")
from capstone import *
from capstone.arm import *
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
md=Cs(CS_ARCH_ARM,CS_MODE_ARM); md.detail=True
def devaddr(v):
    return (0xC0000000<=v<0xE0000000) or (0x20000000<=v<0x30000000) or (0x30000000<=v<0x31000000) or (0xF8000000<=v<0xFFFF0000)
def code(a,n=0xC00):
    o=a-BASE
    return IMG[o:o+n] if 0<=o<len(IMG) else b""
def scan_devs(a,n=0xC00):
    out=[]; calls=[]
    for ins in md.disasm(code(a,n),a):
        if ins.mnemonic in ("ldr","str") and len(ins.operands)>=2:
            m=ins.operands[1]
            if m.type==ARM_OP_MEM and m.mem.base==ARM_REG_PC:
                t=ins.address+8+m.mem.disp; o=t-BASE
                if 0<=o<=len(IMG)-4:
                    v=int.from_bytes(IMG[o:o+4],"little")
                    if devaddr(v) and v not in out: out.append(v)
        if ins.mnemonic=="bl" and ins.operands[0].type==ARM_OP_IMM:
            calls.append(ins.operands[0].imm)
    return out, calls
for tag,fn in (("slot 85",0x0281E484),("slot 73",0x02558024),("slot 77",0x02560864)):
    d,c=scan_devs(fn)
    print("%s main=0x%08X devs=%s direct-calls=%d" % (tag,fn,[hex(x) for x in d],len(c)))
    seen=set(); alldev=set(d)
    for t in c[:40]:
        if t in seen or not (0x02000000<=t<0x03000000): continue
        seen.add(t)
        dd,_=scan_devs(t,0x600)
        alldev|=set(dd)
    print("   one-level devs: %s" % ([hex(x) for x in sorted(alldev)] or "none"))
