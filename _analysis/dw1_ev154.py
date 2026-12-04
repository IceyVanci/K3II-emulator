
"""事件对象 0x40A02B28（槽 153 / id 154）的内容与用途。"""
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,".")
from k3ii.engine import snapshot as S
IMG=open("_analysis/p0_image.bin","rb").read()
c,_=S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
def u32(a):
    try: return int.from_bytes(bytes(uc.mem_read(a,4)),"little")
    except Exception: return None
EV=0x40A02B28
print("事件对象 0x%08X 内容："%EV)
for k in range(8):
    print("   [+0x%02X] = 0x%08X"%(k*4,u32(EV+k*4) or 0))
print("")
print("推算：事件表基址 0x40A01808，步长 0x20 → 槽号 = (0x%08X-0x40A01808)/0x20 = %d，事件 id = %d"%(
    EV,(EV-0x40A01808)//0x20,((EV-0x40A01808)//0x20)+1))
# 找谁引用这个地址（字面量）
nd=struct.pack("<I",EV); IM=IMG; hits=[]; i=0
while True:
    j=IM.find(nd,i)
    if j<0: break
    hits.append(0x02000000+j); i=j+1
print("")
print("镜像里以字面量引用该地址：%d 处 %s"%(len(hits),", ".join("0x%08X"%x for x in hits[:6])))
# 事件表基址引用
nd=struct.pack("<I",0x40A01808); hits2=[]; i=0
while True:
    j=IM.find(nd,i)
    if j<0: break
    hits2.append(0x02000000+j); i=j+1
print("事件表基址 0x40A01808 被引用：%d 处 %s"%(len(hits2),", ".join("0x%08X"%x for x in hits2[:6])))
