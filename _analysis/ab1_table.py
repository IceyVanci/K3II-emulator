import sys, re
sys.path.insert(0,".")
from capstone import *
from k3ii.engine.cpu import Cpu
from k3ii.engine import snapshot as S
img=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
def lit(ins_addr):
    o=ins_addr-BASE
    i=list(md.disasm(img[o:o+4], ins_addr))[0]
    m=re.search(r"\[pc, #(-?0x[0-9a-f]+|-?\d+)\]", i.op_str)
    if not m: return None
    return ins_addr+8+int(m.group(1),0)
t=lit(0x021299B0)
val=int.from_bytes(img[t-BASE:t-BASE+4],"little")
print("0x021299B0 的字面量 -> @0x%08X = 0x%08X" % (t,val))
c,_=S.restore(img, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
def u32(a):
    try: return int.from_bytes(bytes(uc.mem_read(a,4)),"little")
    except Exception: return None
cnt=u32(val); base=u32(val+4)
print("全局 0x%08X: 长度=%s 基址=%s" % (val, cnt, hex(base) if base else base))
if base and 0x40000000<=base<0xC0000000 and cnt and cnt<64:
    print("前 %d 个 80 字节条目:" % min(cnt,12))
    for i in range(min(cnt,12)):
        e=base+i*0x50
        w=[u32(e+k) for k in range(0,0x50,4)]
        print("   [%2d] 0x%08X: %s" % (i,e," ".join("0x%08X"%(x or 0) for x in w)))
