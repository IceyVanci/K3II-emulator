
"""在「检查数据就绪」那一刻注入，保证不被后续写覆盖。"""
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,".")
import unicorn
from k3ii.engine.cpu import Cpu
IMG=open("_analysis/p0_image.bin","rb").read()

def run(inject, label):
    c=Cpu(IMG, mode="strict", with_devices=True)
    uc=c.mu
    usio=[d for d in c.router.devices if getattr(d,"name","")=="usio"][0]
    state={"armed":False}
    got=[]
    def on_read(uc,access,address,size,value,user):
        if address==0x30080013:
            # 数据就绪检查之前：写入数据并把 bit2 置位
            uc.mem_write(0x30080014, bytes([inject & 0xFF, (inject>>8)&0xFF]))
            cur=int.from_bytes(bytes(uc.mem_read(address,size)),"little")
            uc.mem_write(address, bytes([cur | 0x04]))
        elif address==0x30080014:
            got.append((c.ins, int.from_bytes(bytes(uc.mem_read(address,size)),"little")))
    uc.hook_add(unicorn.UC_HOOK_MEM_READ,on_read)
    c.timer_enable=True
    st=c.run(max_ins=40_000_000)
    print("%-20s 控制台=%-14r 实读=%s"%(label, usio.get_text()[:20], got[:4]))

run(0x41,"注入 'A'(0x41)")
run(0x1B,"注入 ESC(0x1B)")
run(0x30,"注入 '0'(0x30)")
