
"""rev112：把按键桩装上之后再跑一次完整启动，看固件行为是否改变。

这是 keypad 模块的「集成级」检验：
  * 基线（不装桩）里 0x0209BFE8 命中 0 次；
  * 装上桩之后会不会被调度到？如果会，说明缺失段就是唯一阻塞。
"""
import sys, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import UC_ARM_REG_PC
from k3ii.engine.cpu import Cpu
from k3ii.host.keypad import KeyPad

IMG=open("_analysis/p0_image.bin","rb").read()
WATCH={"sample":0x0209BFE8,"poll":0x0209C02C,"next":0x020B8DF8,
       "slice":0x0209C05C,"LV":0x026743B0,"disp_entry":0x026C2550,"layer_prog":0x024F3C20}

def run(with_pad):
    c=Cpu(IMG, mode="strict", with_devices=True)
    if with_pad:
        pad=KeyPad(c)
        pad.set_buttons(0b00000101)
    H=collections.Counter()
    def oncode(uc,address,size,user):
        n=WATCH.get(address)
        if n is not None: H[n]+=1
    h=c.mu.hook_add(unicorn.UC_HOOK_CODE,oncode)
    c.timer_enable=True
    st=c.run(max_ins=1_200_000_000)
    c.mu.hook_del(h)
    txt=""
    for d in c.router.devices:
        if getattr(d,"name","")=="usio": txt=d.get_text()
    def u8(a):
        try: return int.from_bytes(bytes(c.mu.mem_read(a,1)),"little")
        except Exception: return None
    cnt=collections.Counter()
    for s in range(96):
        v=u8(0x409F8008+s*0xF0+0x3B)
        if v is None: break
        cnt[v]+=1
    unb=sum(1 for r in c.journal.records if "unmapped" in str(getattr(r,"reason","")))
    return dict(stop=st["stop_reason"], ins=st["instructions"], console=txt[:12],
                tasks=dict(cnt), unmapped=unb, hits=dict(H),
                devw=sum(1 for r in c.journal.records if getattr(r,"kind","")=="W"))

base=run(False)
print("基线        :", base)
pad =run(True)
print("装按键桩后  :", pad)
print("")
print("差异:")
for k in base:
    if base[k]!=pad[k]:
        print("   %-10s %r -> %r"%(k, base[k], pad[k]))
if base==pad:
    print("   无差异")
