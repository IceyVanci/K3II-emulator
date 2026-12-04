
"""正确注入：直接写 Unicorn 映射页（设备页只在写入时从 dev.mem 同步）。"""
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,".")
import unicorn
from k3ii.engine.cpu import Cpu
IMG=open("_analysis/p0_image.bin","rb").read()

def run(inject, label, at=15_830_000):
    c=Cpu(IMG, mode="strict", with_devices=True)
    uc=c.mu
    usio=[d for d in c.router.devices if getattr(d,"name","")=="usio"][0]
    done={"v":False}
    got=[]
    def on_code(uc,address,size,user):
        if not done["v"] and c.ins>=at:
            done["v"]=True
            uc.mem_write(0x30080014, bytes([inject & 0xFF, (inject>>8)&0xFF]))
            cur=int.from_bytes(bytes(uc.mem_read(0x30080013,1)),"little")
            uc.mem_write(0x30080013, bytes([cur | 0x04]))
    def on_read(uc,access,address,size,value,user):
        if address==0x30080014:
            got.append((c.ins, int.from_bytes(bytes(uc.mem_read(address,size)),"little")))
    uc.hook_add(unicorn.UC_HOOK_CODE,on_code)
    uc.hook_add(unicorn.UC_HOOK_MEM_READ,on_read)
    c.timer_enable=True
    st=c.run(max_ins=40_000_000)
    print("%-20s 控制台=%-14r 0x30080014 实读=%s"%(label, usio.get_text()[:20], got[:4]))

run(0x00,"基线(写 0x00)")
run(0x41,"注入 0x41('A')")
run(0x1B,"注入 0x1B(ESC)")
run(0x20,"注入 0x20(空格)")
