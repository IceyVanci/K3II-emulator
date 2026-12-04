
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000; N=len(IMG)
def u32(a):
    o=a-BASE
    return struct.unpack_from("<I",IMG,o)[0] if 0<=o<=N-4 else None
def txt(a,n=64):
    o=a-BASE
    return "".join(chr(c) if 32<=c<127 else "." for c in IMG[o:o+n]) if 0<=o<N else ""
print("=== 引用端口工厂虚表 0x02A5FCB4 的数据 ===")
for o in range(0,N-3,4):
    w=struct.unpack_from("<I",IMG,o)[0]
    if w==0x02A5FCB4:
        a=BASE+o
        print("  0x%08X" % a)
        for k in range(-0x18,0x1c,4):
            v=u32(a+k); extra=""
            if v and 0x02000000<=v<0x03000000:
                s=txt(v,40)
                if sum(1 for c in s[:24] if 32<=ord(c)<127)>=10: extra="  '%s'"%s
            print("       %+4d 0x%08X = 0x%08X%s"%(k,a+k,v or 0,extra))
print("")
print("=== 端口对象结构（构造器写入的偏移）===")
print("  0x00 vptr(0x02A5828C)  0x08 第二 vptr(0x02A582A8)  0x10 互斥量")
print("  0x18 SIO/SSIO 通道    0x1C res#0xa7  0x20 res#0x2e  0x24 res#0x2f(引脚)")
print("  0x28 res#0x5d          0x2C res#0xe0  0x30/0x34/0x38 res#0x31/0x32/0x33")
print("  0x3C..0x57 28 字节寄存器镜像   0x58..0x5C 探测读回的 5 个寄存器   0x62/0x63/0x65 标志")
