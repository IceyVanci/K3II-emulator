
"""按键注入实验：在 USIO 0x30080014 里放一个字节，看固件反应是否变化。"""
import sys, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,".")
import unicorn
from k3ii.engine.cpu import Cpu

IMG=open("_analysis/p0_image.bin","rb").read()

def run(inject, label):
    c=Cpu(IMG, mode="strict", with_devices=True)
    uc=c.mu
    # 找 usio 设备
    usio=None
    for d in c.router.devices:
        if getattr(d,"name","")=="usio": usio=d
    if usio is None:
        print("找不到 usio 设备"); return
    if inject is not None:
        usio.mem[0x14] = inject & 0xFF
        usio.mem[0x15] = (inject>>8) & 0xFF
    # 记录按键路径读到的数据
    got=[]
    def on_read(uc,access,address,size,value,user):
        if address==0x30080014:
            got.append((c.ins,value))
    uc.hook_add(unicorn.UC_HOOK_MEM_READ,on_read)
    c.timer_enable=True
    st=c.run(max_ins=60_000_000)
    txt=usio.get_text()
    print("%-16s stop=%-16s ins=%-12d 控制台=%r  0x30080014 读=%s"%(
        label, st["stop_reason"], st["instructions"], txt[:30], got[:6]))
    return st, txt, got

run(None, "无注入")
run(0x00, "注入 0x00")
run(0x20, "注入 0x20(空格)")
run(0xFF, "注入 0xFF")
run(0x31, "注入 0x31('1')")
