
"""正确的注入时机：初始化之后、按键读取之前写入数据寄存器。"""
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import UC_ARM_REG_PC,UC_ARM_REG_R1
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
            usio.mem[0x14]=inject & 0xFF
            usio.mem[0x15]=(inject>>8)&0xFF
            # 同时把 +0x13 的 bit2 置位（数据就绪）
            usio.mem[0x13]=usio.mem[0x13]|0x04
    def on_read(uc,access,address,size,value,user):
        if address==0x30080014: got.append((c.ins,value))
    uc.hook_add(unicorn.UC_HOOK_CODE,on_code)
    uc.hook_add(unicorn.UC_HOOK_MEM_READ,on_read)
    c.timer_enable=True
    st=c.run(max_ins=60_000_000)
    print("%-18s ins=%-11d 控制台=%-12r 读=0x30080014:%s"%(
        label, st["instructions"], usio.get_text()[:20], got[:4]))

run(0x00,"无注入(0x00)")
run(0x41,"注入 0x41('A')")
run(0x20,"注入 0x20(空格)")
run(0xFF,"注入 0xFF")
