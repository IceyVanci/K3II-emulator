
# -*- coding: utf-8 -*-
"""m16_service_registry —— 服务注册表：功能码低字节 = 服务号，表项 56 字节，项内 +4 是服务对象。"""
import os, sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
for p in (ROOT,HERE):
    if p not in sys.path: sys.path.insert(0,p)
import profiles
from capstone import *
IMG=open(os.path.join(HERE,"p0_image.bin"),"rb").read(); BASE=0x02000000
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
def iw(a): return struct.unpack_from("<I", IMG, a-BASE)[0]
cpu,_=profiles.build("P-resume"); mu=cpu.mu
def u32(a):
    try: return int.from_bytes(bytes(mu.mem_read(a,4)),"little")
    except Exception: return None
SLOT=0x02135400        # ldr r1,[pc,#-0xf54] 的字面量槽
gl=iw(SLOT)
print("注册表描述符全局 = 0x%08X（镜像值 0x%08X）" % (gl, iw(gl) if 0x02000000<=gl<0x03000000 else gl))
count=u32(gl); base=u32(gl+8)
print("  项数 [gl] = %s，表基址 [gl+8] = 0x%08X" % (count, base or 0))
if count and base:
    print("  表项 56 字节；前 %d 项：" % min(count,20))
    for k in range(min(count,20)):
        e=base+k*56
        obj=u32(e+4)
        h18=u32(obj+0x18) if obj else None
        h1c=u32(obj+0x1c) if obj else None
        f0=u32(e); f8=u32(e+8)
        print("    #%-2d 表项=0x%08X [0]=0x%08X [4]obj=0x%08X [8]=0x%08X  obj+0x18=0x%08X obj+0x1c=0x%08X"
              % (k+1, e, f0 or 0, obj or 0, f8 or 0, h18 or 0, h1c or 0))
        if h18 and 0x02000000 <= h18 < 0x03000000:
            ins=list(md.disasm(bytes(IMG[h18-BASE:h18+8-BASE]), h18))
            print("          处理函数首指令：%s %s" % (ins[0].mnemonic, ins[0].op_str) if ins else "          (无法反汇编)")
