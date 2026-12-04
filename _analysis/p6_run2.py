
import sys
sys.path.insert(0,".")
from k3ii.engine.cpu import Cpu
import unicorn
from unicorn import arm_const as A
img=open("_analysis/p0_image.bin","rb").read()
cpu=Cpu(img, mode="discovery", with_devices=True)
code={}
def mkcode(key):
    def cb(uc,addr,size,user):
        code.setdefault(key,[])
        if len(code[key])<12: code[key].append(addr)
    return cb
cpu.mu.hook_add(unicorn.UC_HOOK_CODE,mkcode("init26C2"),begin=0x26C2400,end=0x26C3000)
cpu.mu.hook_add(unicorn.UC_HOOK_CODE,mkcode("task266A"),begin=0x266A400,end=0x266A600)
cpu.mu.hook_add(unicorn.UC_HOOK_CODE,mkcode("mod24C4"),begin=0x24C4000,end=0x24C9000)
ev=[]
def mk(key,cap=120):
    def cb(uc,access,address,size,value,user):
        if len(ev)<cap: ev.append((key,access,uc.reg_read(A.UC_ARM_REG_PC),address,size,value))
    return cb
# IO_PRO family extras
cpu.mu.hook_add(unicorn.UC_HOOK_MEM_READ,mk("IO_PRO+200"),begin=0x20000200,end=0x20000400)
cpu.mu.hook_add(unicorn.UC_HOOK_MEM_WRITE,mk("IO_PRO+200"),begin=0x20000200,end=0x20000400)
# sysctl/pinmux 0xD0000000..0xD0001000
cpu.mu.hook_add(unicorn.UC_HOOK_MEM_READ,mk("sysctlD0"),begin=0xD0000000,end=0xD0001000)
cpu.mu.hook_add(unicorn.UC_HOOK_MEM_WRITE,mk("sysctlD0"),begin=0xD0000000,end=0xD0001000)
st=cpu.run(max_ins=4000000)
print("ins=%s stop=%s pc=%08X"%(st.get("instructions"),st.get("stop_reason"),cpu.mu.reg_read(A.UC_ARM_REG_PC)))
print("code hit counts:")
for k,v in code.items():
    print("  %-10s n_first=%s  %s"%(k,len(v),["%08X"%x for x in v]))
print("\nevents (capped 120):")
names={16:"R",17:"W",18:"F"}
for k,acc,pc,a,sz,val in ev:
    print("  %-10s %s pc=%08X addr=%08X size=%d val=%s"%(k,names.get(acc,acc),pc,a,sz,("%08X"%val) if acc==17 else "-"))
