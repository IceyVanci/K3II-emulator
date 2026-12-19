# -*- coding: utf-8 -*-
# E4-lite (optional, read-only): watch A9 reads/writes to 120-slot service table during P-cold/P-resume windows.
# 只读加载 p0_image/boot.k3s；不改文件/引擎；运行前后资产 SHA 打印。仅内存 hook。
import collections, hashlib, os, sys, time
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(os.path.dirname(HERE)); AN=os.path.join(ROOT,'_analysis')
for p in (ROOT,AN):
    if p not in sys.path: sys.path.insert(0,p)
from unicorn import UC_HOOK_MEM_READ, UC_HOOK_MEM_WRITE
from unicorn.arm_const import UC_ARM_REG_PC
import profiles
IMAGE=os.path.join(AN,'p0_image.bin'); CKPT=os.path.join(ROOT,'_checkpoints','boot.k3s')
BASE=0x40A09008; SLOTS=120; STRIDE=56; LO=BASE; HI=BASE+SLOTS*STRIDE
BUDGET=int(os.environ.get('E4_BUDGET','10000000')); WALL=float(os.environ.get('E4_WALL','60'))
def dig(p):
    h=hashlib.sha256(); st=os.stat(p)
    with open(p,'rb') as f:
        for b in iter(lambda:f.read(1048576),b''): h.update(b)
    return h.hexdigest(), st.st_size, st.st_mtime_ns
before={p:dig(p) for p in (IMAGE,CKPT)}
print('E4-lite table 0x%08X..0x%08X slots=%d stride=%d budget=%d' % (LO,HI,SLOTS,STRIDE,BUDGET))
for arm in ('P-cold','P-resume'):
    cpu,prof=profiles.build(arm); start=cpu.ins; ticks0=cpu.timer_ticks; target=start+BUDGET
    entry=cpu.mu.reg_read(UC_ARM_REG_PC) if prof['start']=='checkpoint' else profiles.RESET_ENTRY
    rc=collections.Counter(); wc=collections.Counter(); raddr=collections.Counter(); waddr=collections.Counter(); pca=collections.defaultdict(collections.Counter); samples=[]; state={'reads':0,'writes':0}
    def on_read(u,access,address,size,value,user):
        state['reads']+=1; pc=u.reg_read(UC_ARM_REG_PC)&0xFFFFFFFF; rc[pc]+=1; raddr[(address,size)]+=1; pca[pc][(address,size)]+=1
        if len(samples)<15: samples.append(('R',cpu.ins,pc,address,size))
    def on_write(u,access,address,size,value,user):
        state['writes']+=1; pc=u.reg_read(UC_ARM_REG_PC)&0xFFFFFFFF; wc[pc]+=1; waddr[(address,size)]+=1
        if len(samples)<15: samples.append(('W',cpu.ins,pc,address,size))
    hr=cpu.mu.hook_add(UC_HOOK_MEM_READ,on_read,begin=LO,end=HI-1); hw=cpu.mu.hook_add(UC_HOOK_MEM_WRITE,on_write,begin=LO,end=HI-1)
    t0=time.perf_counter(); guard=0; stop=''
    try:
        while cpu.ins<target and guard<200:
            guard+=1; cpu._stop_reason=''; cpu.run(entry=entry,max_ins=target); entry=cpu.mu.reg_read(UC_ARM_REG_PC)
            if time.perf_counter()-t0>WALL: stop='wall'; break
            if cpu._stop_reason in ('uc-error','strict-unknown-access','strict-noexec','guard'): stop=cpu._stop_reason; break
            if cpu._stop_reason=='idle-wfi': stop='idle-wfi'; break
    except Exception as e: stop='exc:%r'%(e,)
    wall=time.perf_counter()-t0; stop=stop or cpu._stop_reason or 'max-ins'
    cpu.mu.hook_del(hr); cpu.mu.hook_del(hw)
    print('=== %s executed=%d ticks=%d->%d stop=%r wall=%.2fs reads=%d writes=%d distinct_read_addrs=%d distinct_write_addrs=%d' % (arm,cpu.ins-start,ticks0,cpu.timer_ticks,stop,wall,state['reads'],state['writes'],len(raddr),len(waddr)))
    print('  read_pcs_top:', [(hex(k),v) for k,v in rc.most_common(12)])
    print('  write_pcs_top:', [(hex(k),v) for k,v in wc.most_common(12)])
    print('  read_addr_top:', [('0x%08X'%a,sz,n,'slot=%d'%((a-BASE)//STRIDE),'off=%d'%((a-BASE)%STRIDE)) for (a,sz),n in raddr.most_common(20)])
    print('  read_pc_addr_top:', {('0x%08X'%pc): [('0x%08X'%a,sz,n) for (a,sz),n in c.most_common(6)] for pc,c in list(pca.items())[:12]})
    print('  event_samples(first15):', [(x[0],x[1],hex(x[2]),'0x%08X'%x[3],x[4]) for x in samples])
after={p:dig(p) for p in (IMAGE,CKPT)}; print('ASSET_UNCHANGED=', before==after)
