
"""LVS+0x9744 指向的对象是谁？先看候选对象 +4 处是不是合法 vptr。"""
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,".")
from k3ii.engine import snapshot as S
IMG=open("_analysis/p0_image.bin","rb").read()
c,_=S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
def u32(a):
    try: return int.from_bytes(bytes(uc.mem_read(a,4)),"little")
    except Exception: return None
cands={
 "显示管理器 0x4047CC28":0x4047CC28,
 "应用对象   0x40484708":0x40484708,
 "显示对象   0x40BBDA60":0x40BBDA60,
 "+0x1C 子对象 0x40B627D0":0x40B627D0,
 "+0x20 子对象 0x40B62830":0x40B62830,
}
print("%-26s %-12s %-12s %s"%("候选","[P]","[P+4]","判定"))
for name,p in cands.items():
    a=u32(p); b=u32(p+4)
    ok = (b is not None and 0x02000000<=b<0x03000000)
    print("%-26s %-12s %-12s %s"%(name,"0x%08X"%(a or 0),"0x%08X"%(b or 0),
        "合法 vptr（代码区）" if ok else "不是 vptr"))
print("")
print("另外：LVS+0x9758 之前被 0x02662C04 写成显示对象；0x9744 与它相邻，可能也是同类子对象。")
for off in range(0x9730,0x9770,4):
    print("   参考 LVS 字段偏移 +0x%04X"%off)
