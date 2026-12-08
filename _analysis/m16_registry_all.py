
# -*- coding: utf-8 -*-
"""m16_registry_all —— 全量 120 项服务注册表：区分「默认桩」与「真有实现」，并给出处理函数集合。"""
import os, sys, struct, collections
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
gl=iw(0x02135400); count=u32(gl); base=u32(gl+8)
print("注册表：全局 0x%08X 项数 %d 表基址 0x%08X" % (gl, count, base))
rows=[]
for k in range(count):
    e=base+k*56
    obj=u32(e+4); h=u32(obj+0x18) if obj else None
    rows.append((k+1, obj, h, u32(e), u32(e+8)))
handlers=collections.Counter(h for _,_,h,_,_ in rows)
print()
print("处理函数去重后 %d 个：" % len(handlers))
for h,c in handlers.most_common():
    print("   0x%08X ×%-4d %s" % (h or 0, c, "（默认桩）" if c>50 else ""))
print()
groups=collections.defaultdict(list)
for idx,obj,h,a0,a8 in rows:
    groups[(obj,h)].append(idx)
print("按（对象,处理函数）分组：%d 组" % len(groups))
for (obj,h),idxs in sorted(groups.items(), key=lambda kv: -len(kv[1])):
    print("   obj=0x%08X handler=0x%08X 服务号 %s" % (obj or 0, h or 0,
          ("#%d-#%d" % (idxs[0], idxs[-1])) if len(idxs)>2 else ("#%d,#%d"%(idxs[0],idxs[-1]) if len(idxs)==2 else "#%d"%idxs[0])))
print()
print("非默认桩的服务（对象不是 0x%08X）：" % (0x02153740,))
for idx,obj,h,a0,a8 in rows:
    if obj != 0x02153740:
        print("   #%-3d obj=0x%08X handler=0x%08X  [0]=0x%08X [8]=0x%08X" % (idx, obj or 0, h or 0, a0 or 0, a8 or 0))
