
"""rev77：把 HDMI 块的 +0x09 bit1 强制为 1（它是唯一被周期轮询的状态位），
看固件行为是否改变。"""
import sys, hashlib
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,".")
from k3ii.engine.cpu import Cpu
IMG=open("_analysis/p0_image.bin","rb").read()

def run(patch09, label):
    c=Cpu(IMG, mode="strict", with_devices=True)
    uc=c.mu
    if patch09 is not None:
        dev=None
        for d in c.router.devices:
            if getattr(d,"base",None)==0x30018000: dev=d
        if dev is None:
            print("找不到 hdmi 设备"); return
        dev.mem[9] = patch09 & 0xFF
        # 需要在每次写之后保持，所以包一层 write
        orig=dev.write
        def w(off,value,size=4,_o=orig,_d=dev,_p=patch09):
            r=_o(off,value,size)
            _d.mem[9]=_p & 0xFF
            l=[(8, bytes(_d.mem[8:12]))]
            return (r or []) + l
        dev.write=w
        # 同步到客户机页
        uc.mem_write(0x30018000, bytes(dev.mem))
    c.timer_enable=True
    st=c.run(max_ins=1_200_000_000)
    txt=""
    for d in c.router.devices:
        if getattr(d,"name","")=="usio": txt=d.get_text()
    print("%-14s stop=%-16s ins=%-12d 控制台=%r"%(label,st["stop_reason"],st["instructions"],txt[:30]))
    # 顺便看任务表
    def u8(a):
        try: return int.from_bytes(bytes(uc.mem_read(a,1)),"little")
        except Exception: return None
    import collections
    cnt=collections.Counter()
    for s in range(96):
        v=u8(0x409F8008+s*0xF0+0x3B)
        if v is None: break
        cnt[v]+=1
    print("            任务状态分布:",dict(cnt))
    return c

base=run(None,"基线(不补)")
p2=run(0x02,"强制 +0x09 bit1=1")
p0=run(0x00,"强制 +0x09 全 0")
