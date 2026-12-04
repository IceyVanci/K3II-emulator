# -*- coding: utf-8 -*-
"""Hunt for runtime-built pointers to the 0x02704028 / 0x02703F98 / 0x02704044 family."""
import struct
BASE=0x02000000
img=open("_analysis/p0_image.bin","rb").read(); N=len(img)
words=struct.unpack_from("<%dI"%(N//4), img, 0)

def rotimm(w):
    imm8 = w & 0xFF; rot = ((w >> 8) & 0xF) * 2
    v = ((imm8 >> rot) | (imm8 << (32 - rot))) & 0xFFFFFFFF
    return v

movw=[]; movt=[]; adr=[]
for i,w in enumerate(words):
    a=BASE+i*4
    op = w & 0x0FF00000
    if op == 0x03000000:   # movw
        imm = ((w>>16)&0xF)<<12 | (w & 0xFFF)
        movw.append((a,(w>>12)&0xF,imm))
    elif op == 0x03400000: # movt
        imm = ((w>>16)&0xF)<<12 | (w & 0xFFF)
        movt.append((a,(w>>12)&0xF,imm))
    elif (w & 0x0FEF0000) in (0x028F0000, 0x024F0000):
        v = (a+8+rotimm(w)) & 0xFFFFFFFF if (w & 0x0FEF0000)==0x028F0000 else (a+8-rotimm(w)) & 0xFFFFFFFF
        adr.append((a,(w>>12)&0xF,v))

print("movw=%d movt=%d adr=%d" % (len(movw),len(movt),len(adr)))
WANT_LO = {0x4028:"0x02704028", 0x3F98:"0x02703F98", 0x4038:"0x02704038", 0x4044:"0x02704044"}
print()
print("== movw imm16 in target low halves ==")
for a,rd,imm in movw:
    if imm in WANT_LO:
        # look for a movt of 0x0270 to same rd within +-0x40
        near=[]
        for a2,rd2,imm2 in movt:
            if rd2==rd and imm2==0x0270 and abs(a2-a)<=0x40:
                near.append(a2)
        print("   %08X movw r%d,#0x%04X (%s)  paired movt: %s" %
              (a,rd,imm,WANT_LO[imm], [("%08X"%x) for x in near]))
print()
print("== ADR/add pc computing a target in 02703F00..02704100 ==")
for a,rd,v in adr:
    if 0x02703F00 <= v < 0x02704100:
        print("   %08X adr r%d -> %08X" % (a,rd,v))
print()
print("== ADR targets inside 02703A00..02704100 (all) ==")
n=0
for a,rd,v in adr:
    if 0x02703A00 <= v < 0x02704100:
        n+=1
print("   count", n)
