
import sys
sys.path.insert(0,".")
from k3ii.engine.cpu import Cpu
import unicorn
from unicorn import arm_const as A
img=open("_analysis/p0_image.bin","rb").read()
cpu=Cpu(img, mode="discovery", with_devices=True)
code_hits=[]; regs={"A":[],"B":[],"C":[]}
def on_code(uc,addr,size,user):
    if len(code_hits)<40: code_hits.append(addr)
def mk(key,cap=200):
    def cb(uc,access,address,size,value,user):
        if len(regs[key])<cap:
            regs[key].append((access,uc.reg_read(A.UC_ARM_REG_PC),address,size,value))
    return cb
cpu.mu.hook_add(unicorn.UC_HOOK_CODE,on_code,begin=0x24C4000,end=0x24C9000)
# A: IO_PRO 0x20000000..0x20000200 ; B: IO_B2Y 0x20022000..0x20023000 ; C: CHIPTOP 0xD0001000..0xD0002000
cpu.mu.hook_add(unicorn.UC_HOOK_MEM_VALID|unicorn.UC_HOOK_MEM_READ|unicorn.UC_HOOK_MEM_WRITE,0,mk("A"),begin=0x20000000,end=0x20000200) if False else None
cpu.mu.hook_add(unicorn.UC_HOOK_MEM_READ,mk("A"),begin=0x20000000,end=0x20000200)
cpu.mu.hook_add(unicorn.UC_HOOK_MEM_WRITE,mk("A"),begin=0x20000000,end=0x20000200)
cpu.mu.hook_add(unicorn.UC_HOOK_MEM_READ,mk("B"),begin=0x20022000,end=0x20023000)
cpu.mu.hook_add(unicorn.UC_HOOK_MEM_WRITE,mk("B"),begin=0x20022000,end=0x20023000)
cpu.mu.hook_add(unicorn.UC_HOOK_MEM_READ,mk("C"),begin=0xD0001000,end=0xD0002000)
cpu.mu.hook_add(unicorn.UC_HOOK_MEM_WRITE,mk("C"),begin=0xD0001000,end=0xD0002000)
st=cpu.run(max_ins=4000000)
print("ins=%s stop=%s irq=%s pc=%08X"%(st.get("instructions"),st.get("stop_reason"),st.get("irq"),cpu.mu.reg_read(A.UC_ARM_REG_PC)))
print("A) code in 0x24C4000..0x24C9000:",len(code_hits),["%08X"%x for x in code_hits[:8]])
names={16:"READ",17:"WRITE",18:"FETCH"}
for k,label in (("A","IO_PRO 0x20000000..0x20000200 (LVDS)"),("B","IO_B2Y 0x20022000..0x20023000"),("C","CHIPTOP 0xD0001000..0xD0002000")):
    ev=regs[k]
    print("\n%s : %d events"%(label,len(ev)))
    for acc,pc,a,sz,v in ev[:25]:
        print("   %-5s pc=%08X addr=%08X size=%d val=%s"%(names.get(acc,acc),pc,a,sz,("%08X"%v) if acc==17 else "-"))
