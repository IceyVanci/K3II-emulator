# probe_next.py — 给 0xF8100604 一个『写完即清零』的最小语义，看固件推进到哪
import sys, collections
from unicorn import *
from unicorn.arm_const import *
BASE=0x02000000; IMG=open(sys.argv[1],'rb').read(); MAX=int(sys.argv[2]) if len(sys.argv)>2 else 2000000
mu=Uc(UC_ARCH_ARM, UC_MODE_ARM); mu.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A9)
mu.mem_map(BASE,0x04000000-BASE); mu.mem_map(0xC0000000,0x10000); mu.mem_write(BASE,IMG)
stub=set(); count=[0]; tl=[]; acc=collections.Counter()
def ensure(a):
    p=a&~0xFFF
    if p in stub: return False
    try: mu.mem_map(p,0x1000)
    except UcError: pass
    stub.add(p); return True
def h_unmapped(uc,access,address,size,value,user):
    if ensure(address): tl.append((count[0],address,access,uc.reg_read(UC_ARM_REG_PC)))
    return True
def h_write(uc,access,address,size,value,user):
    if address==0xF8100604:
        mu.mem_write(0xF8100604, b'\x00\x00\x00\x00')   # 命令写入立即完成
    if address&~0xFFF in stub: acc['W:0x%08x'%address]+=1
def h_read(uc,access,address,size,value,user):
    if address&~0xFFF in stub: acc['R:0x%08x'%address]+=1
def h_code(uc,address,size,user):
    count[0]+=1
    if count[0]>=MAX: uc.emu_stop()
mu.hook_add(UC_HOOK_MEM_UNMAPPED,h_unmapped); mu.hook_add(UC_HOOK_MEM_WRITE,h_write)
mu.hook_add(UC_HOOK_MEM_READ,h_read); mu.hook_add(UC_HOOK_CODE,h_code)
try: mu.emu_start(BASE+0x200,0,0,MAX)
except UcError as e: print('UcError:',e)
print('指令 %d  PC=0x%08x  补桩页 %d'%(count[0],mu.reg_read(UC_ARM_REG_PC),len(stub)))
print('')
print('== 新的首次接触时间线 ==')
for t in tl[:30]:
    k={1:'READ',16:'FETCH',17:'WRITE'}.get(t[2],str(t[2]))
    print('  #%-8d 0x%08x %-5s pc=0x%08x'%(t[0],t[1],k,t[3]))
print('')
print('== 热点访问 TOP 12 ==')
for k,c in acc.most_common(12): print('  %-14s x%d'%(k,c))