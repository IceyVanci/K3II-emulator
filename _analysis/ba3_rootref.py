import struct
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
T=0x022ED664
lit=struct.pack("<I",T); out=[]; i=IMG.find(lit)
while i>=0 and len(out)<12:
    out.append(BASE+i); i=IMG.find(lit,i+1)
print("literals to 0x%08X: %s" % (T,[hex(x) for x in out]))
adr=[]
for i in range(len(IMG)//4):
    w=int.from_bytes(IMG[i*4:i*4+4],"little")
    if (w>>28)!=0xE: continue
    op=w & 0x0FEF0000
    if op not in (0x028F0000,0x024F0000): continue
    imm=w & 0xFFF; rot=((w>>8)&0xF)*2
    if rot: imm=((imm>>rot)|(imm<<(32-rot))) & 0xFFFFFFFF
    a=BASE+i*4
    t2=a+8+imm if op==0x028F0000 else a+8-imm
    if t2==T: adr.append(a)
print("adr refs: %s" % [hex(x) for x in adr])
if lit or adr:
    import sys
    sys.path.insert(0,".")
    from capstone import *
    md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
    a=(lit or adr)[0]
    print("=== context around 0x%08X ===" % a)
    for ins in md.disasm(IMG[a-BASE-0x60:a-BASE+0x60], a-0x60):
        print("%08X: %-8s %s"%(ins.address," ".join("%02X"%b for b in ins.bytes), ins.mnemonic+" "+ins.op_str))
