
import struct, sys
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
img=open("_analysis/p0_image.bin","rb").read(); BASE=0x02000000
md=Cs(CS_ARCH_ARM, CS_MODE_ARM)
def W(a):
    o=a-BASE
    return struct.unpack_from("<I",img,o)[0] if 0<=o<=len(img)-4 else None
def note(i):
    extra=""
    if i.mnemonic=="ldr" and "[pc," in i.op_str:
        try:
            imm=int(i.op_str.split("#")[1].split("]")[0],0)
            tgt=i.address+8+imm
            v=W(tgt)
            if v is not None: extra="   ; [%08X] = %08X"%(tgt,v)
        except Exception: pass
    if i.mnemonic=="add" and "pc," in i.op_str.replace(" ",""):
        try:
            imm=int(i.op_str.split("#")[1],0)
            extra="   ; = %08X"%((i.address+8+imm)&0xFFFFFFFF)
        except Exception: pass
    return extra
def dis(a0,a1):
    o0=a0-BASE
    for i in md.disasm(img[o0:o0+(a1-a0)], a0):
        print("  %08X  %-8s %-34s%s"%(i.address,i.bytes.hex(),i.mnemonic+" "+i.op_str,note(i)))
if __name__=="__main__":
    dis(int(sys.argv[1],16),int(sys.argv[2],16))
