# probe_skip.py — 强制跳过『等 0xF8100604 归零』的轮询，看下一个硬件需求
import sys, collections
from unicorn import *
from unicorn.arm_const import *
BASE=0x02000000; IMG=open(sys.argv[1],'rb').read(); MAX=int(sys.argv[2]) if len(sys.argv)>2 else 500000
mu=Uc(UC_ARCH_ARM,UC_MODE_ARM); mu.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A9)
mu.mem_map(BASE,0x04000000-BASE); mu.mem_map(0xC0000000,0x10000); mu.mem_write(BASE,IMG)
stub=set(); count=[0]; tl=[]
def h_unmapped(uc,access,address,size,value,user):
    p=address&~0xFFF
    if p not in stub:
        try: uc.mem_map(p,0x1000)
        except UcError: pass
        stub.add(p); tl.append((count[0],address,access,uc.reg_read(UC_ARM_REG_PC)))
    return True
skip=[0]
def h_code(uc,address,size,user):
    count[0]+=1
    if address==0x022E6C24:      # 轮询点：直接把 PC 推到循环之后
        uc.reg_write(UC_ARM_REG_PC,0x022E6C30); skip[0]+=1
    if count[0]>=MAX: uc.emu_stop()
mu.hook_add(UC_HOOK_MEM_UNMAPPED,h_unmapped); mu.hook_add(UC_HOOK_CODE,h_code)
try: mu.emu_start(BASE+0x200,0,0,MAX)
except UcError as e: print('UcError:',e)
print('指令 %d  PC=0x%08x  跳过轮询 %d 次  补桩页 %d'%(count[0],mu.reg_read(UC_ARM_REG_PC),skip[0],len(stub)))
print('')
print('== 首次接触时间线（全量）==')
for t in tl[:40]:
    k={1:'READ',16:'FETCH',17:'WRITE'}.get(t[2],str(t[2]))
    print('  #%-8d 0x%08x %-5s pc=0x%08x'%(t[0],t[1],k,t[3]))