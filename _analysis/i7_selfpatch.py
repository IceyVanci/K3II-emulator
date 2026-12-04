
import sys
sys.path.insert(0,".")
from k3ii.engine.cpu import Cpu
img=open("_analysis/p0_image.bin","rb").read()
c=Cpu(img,mode="strict",with_devices=True,track_pages=True); c.timer_enable=True
IMG_LO=0x02000000; IMG_HI=0x02000000+((len(img)+0xFFF)//0x1000)*0x1000
c.run(max_ins=2_000_000)
dirty=sorted(p<<12 for p in c.dirty_pages)
imgdirty=[a for a in dirty if IMG_LO<=a<IMG_HI]
print("ins=%d stop=%s" % (c.ins,c._stop_reason))
print("脏页总数=%d，其中落在镜像区间的=%d" % (len(dirty), len(imgdirty)))
print("镜像区间脏页:", [hex(a) for a in imgdirty[:10]])
print()
print("0x0213A4D8 处当前内容: %s" % bytes(c.mu.mem_read(0x0213A4D8,4)).hex())
print("镜像文件里同位置    : %s" % img[0x0213A4D8-0x02000000:0x0213A4D8-0x02000000+4].hex())
print()
# 0x0213A4D8 附近的 4 个函数入口，看看是不是全是 bx lr 结尾
for a in (0x0213A4B0,0x0213A4C0,0x0213A4D0,0x0213A4D4,0x0213A4D8):
    print("  %08X: %s" % (a, bytes(c.mu.mem_read(a,4)).hex()))
