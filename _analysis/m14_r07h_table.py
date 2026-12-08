
import sys, struct
IMG=open(r"_analysis/p0_image.bin","rb").read(); BASE=0x02000000
def w(a): return struct.unpack_from("<I", IMG, a-BASE)[0]
print("0x02153AA8 起 12 个字（N是字面量 0x0213EE24 的位置 0x02153AB8）：")
for k in range(12):
    a=0x02153AA8+k*4
    print("  0x%08X = 0x%08X%s" % (a, w(a), "   <<< 切换函数指针" if a==0x02153AB8 else ""))
# 谁引用这块表？找指向 0x02153AA8..0x02153AC0 的字面量
print()
for t in range(0x02153AA8, 0x02153AC0, 4):
    hits=[a for a in range(0x02000000,0x02000000+len(IMG)-4,4) if w(a)==t]
    print("引用 0x%08X 的字面量：%d 个  %s" % (t, len(hits), " ".join("0x%08X"%h for h in hits[:6])))
