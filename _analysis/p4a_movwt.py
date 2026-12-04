
import struct
img = open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
N=len(img)//4
words=struct.unpack_from("<%dI"%N, img, 0)
def armshift(w):
    # E3A0 / E300 pattern helpers
    pass
lo=0x45AC; hi=0x404A
movw=[]; movt=[]
for i,w in enumerate(words):
    if (w & 0x0FF00000)==0x03000000:   # movw (ARM): E30x xxxx
        imm=((w>>16)&0xF)<<12 | (w&0xFFF)
        if imm==lo: movw.append(BASE+i*4)
    if (w & 0x0FF00000)==0x03400000:   # movt (ARM): E34x xxxx
        imm=((w>>16)&0xF)<<12 | (w&0xFFF)
        if imm==hi: movt.append(BASE+i*4)
print("ARM movw #0x%04X sites: %d  %s" % (lo, len(movw), " ".join("%08X"%a for a in movw[:20])))
print("ARM movt #0x%04X sites: %d  %s" % (hi, len(movt), " ".join("%08X"%a for a in movt[:20])))
# Thumb-2 movw/movt (F240/F2C0 ...) - parse imm16
def t_imm16(hw1, hw2):
    return (((hw1>>10)&1)<<11) | (((hw2>>12)&7)<<8) | ((hw1>>0)&0xFF) | (((hw1>>12)&0xF)<<12)
tm=[]
for i in range(N-1):
    w1=words[i]; w2=words[i+1]
    pass
print()
print("total ARM movw sites:", sum(1 for w in words if (w & 0x0FF00000)==0x03000000))
print("total ARM movt sites:", sum(1 for w in words if (w & 0x0FF00000)==0x03400000))
