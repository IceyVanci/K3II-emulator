# -*- coding: utf-8 -*-
# M5-A2: 在被拒那一刻抓现场；并全程盯 -8 的诞生与 DPU 读
import sys, os, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_WRITE, UC_HOOK_MEM_READ, UcError
from unicorn.arm_const import *
from k3ii.engine import snapshot as S
IMG = os.path.join(here, 'p0_image.bin'); SNAP = os.path.join(root, '_checkpoints', 'boot.k3s')
SENT = 0x40BFF000; SCRATCH, SCRATCH_SZ = 0x0F000000, 0x10000
OBJ67_18 = 0x40BBDBC8; SIB = 0x40B62868
REGS = {'r0':UC_ARM_REG_R0,'r1':UC_ARM_REG_R1,'r2':UC_ARM_REG_R2,'r3':UC_ARM_REG_R3,
        'r4':UC_ARM_REG_R4,'r5':UC_ARM_REG_R5,'r6':UC_ARM_REG_R6,'r7':UC_ARM_REG_R7,
        'r8':UC_ARM_REG_R8,'r9':UC_ARM_REG_R9,'r10':UC_ARM_REG_R10,'r11':UC_ARM_REG_R11,
        'r12':UC_ARM_REG_R12,'sp':UC_ARM_REG_SP,'lr':UC_ARM_REG_LR}
def rd(mu, a):
    try: return int.from_bytes(bytes(mu.mem_read(a,4)),'little')
    except Exception: return None
def main():
    img = open(IMG,'rb').read()
    cpu,_ = S.restore(img, S.read(SNAP), mode='strict', with_devices=True)
    mu = cpu.mu; cpu.timer_enable = True
    try: mu.mem_read(SCRATCH,4)
    except Exception: mu.mem_map(SCRATCH, SCRATCH_SZ)
    mu.mem_write(SENT, (0xEAFFFFFE).to_bytes(4,'little'))
    cpu._stop_reason=''; cpu.resume(cpu.ins + 200_000)
    mu.mem_write(OBJ67_18, SIB.to_bytes(4,'little'))
    # --- 交集钩子 ---
    caught = []
    minus8 = []
    dpur = collections.Counter(); dpuw = collections.Counter()
    def on_code(uc, addr, size, user):
        if len(caught) < 4:
            snap = {'pc': addr}
            for k,rid in REGS.items(): snap[k] = uc.reg_read(rid)
            caught.append(snap)
            if len(caught) == 1:
                for r in ('r0','r1','r2','r3','r4','r5','r6','r7'):
                    snap[r+'_m'] = rd(uc, snap[r]) if snap[r] else None
                snap['sp_m+0x00']=rd(uc,snap['sp']); snap['sp_m+0x10']=rd(uc,snap['sp']+0x10)
                snap['sp_m+0x14']=rd(uc,snap['sp']+0x14); snap['sp_m+0x20']=rd(uc,snap['sp']+0x20)
    def on_w(uc,a,address,size,value,user):
        if (value & 0xFFFFFFFF) == 0xFFFFFFF8 and len(minus8) < 8:
            minus8.append((uc.reg_read(UC_ARM_REG_PC), address, size, cpu.ins))
    def on_r(uc,a,address,size,value,user):
        dpur[(uc.reg_read(UC_ARM_REG_PC), address-0x20800000)] += 1
    def on_wd(uc,a,address,size,value,user):
        dpuw[address-0x20800000] += 1
    mu.hook_add(UC_HOOK_CODE, on_code, None, 0x024F4280, 0x024F42A4)
    mu.hook_add(UC_HOOK_MEM_WRITE, on_w, None, 0x40000000, 0x40FFFFFF)
    mu.hook_add(UC_HOOK_MEM_READ, on_r, None, 0x20800000, 0x2082FFFF)
    mu.hook_add(UC_HOOK_MEM_WRITE, on_wd, None, 0x20800000, 0x2082FFFF)
    # 投递事件 107/0x01
    ok={'s':False}
    def hs(uc,a,sz,user):
        if a==SENT: ok['s']=True; uc.emu_stop()
    h=mu.hook_add(UC_HOOK_CODE, hs)
    c0=mu.reg_read(UC_ARM_REG_CPSR); s0=mu.reg_read(UC_ARM_REG_SP)
    l0=mu.reg_read(UC_ARM_REG_LR); p0=mu.reg_read(UC_ARM_REG_PC)
    cpu._pending_irq=None; cpu._irq_due=False; cpu._due_irq=None; cpu._wfi_resume=None
    t0=cpu.timer_enable; cpu.timer_enable=False
    mu.reg_write(UC_ARM_REG_CPSR,(c0 & ~0x1F)|0x13|0xC0)
    mu.reg_write(UC_ARM_REG_LR,SENT); mu.reg_write(UC_ARM_REG_SP,SCRATCH+SCRATCH_SZ-0x10)
    mu.reg_write(UC_ARM_REG_R0,107); mu.reg_write(UC_ARM_REG_R1,0x01)
    try: cpu.run(entry=0x0212A6E0, max_ins=cpu.ins+200_000)
    except UcError: pass
    finally:
        mu.hook_del(h)
        mu.reg_write(UC_ARM_REG_CPSR,c0); mu.reg_write(UC_ARM_REG_SP,s0)
        mu.reg_write(UC_ARM_REG_LR,l0); mu.reg_write(UC_ARM_REG_PC,p0)
        cpu.timer_enable=t0; cpu._stop_reason=''
    print('投递返回 ok=%s ins=%d' % (ok['s'], cpu.ins))
    cpu.timer_enable=True; cpu._stop_reason=''
    try: cpu.run(entry=mu.reg_read(UC_ARM_REG_PC), max_ins=cpu.ins+3_000_000)
    except UcError as e: print('UcError', e)
    print('--- 0x024F4280-0x024F42A4 命中 %d 次 ---' % len(caught))
    for s in caught:
        print('  pc=%08X r0=%08X r1=%08X r2=%08X r3=%08X r4=%08X r5=%08X r6=%08X r7=%08X'
              % (s['pc'],s['r0'],s['r1'],s['r2'],s['r3'],s['r4'],s['r5'],s['r6'],s['r7']))
        print('     sp=%08X lr=%08X  [sp]=%s [+0x10]=%s [+0x14]=%s'
              % (s['sp'],s['lr'],
                 None if s.get('sp_m+0x00') is None else '%08X'%s['sp_m+0x00'],
                 None if s.get('sp_m+0x10') is None else '%08X'%s['sp_m+0x10'],
                 None if s.get('sp_m+0x14') is None else '%08X'%s['sp_m+0x14']))
        if s.get('r0_m') is not None:
            print('     [r0]=%08X [r1]=%s [r2]=%s [r3]=%s [r4]=%s [r5]=%s [r6]=%s [r7]=%s'
                  % (s['r0_m'],
                     *[('-' if s.get(k+'_m') is None else '%08X'%s[k+'_m']) for k in ('r1','r2','r3','r4','r5','r6','r7')]))
    print('--- 写 -8 现场 %d ---' % len(minus8))
    for pc,addr,sz,ins in minus8: print('   pc=%08X -> %08X size=%d ins=%d' % (pc,addr,sz,ins))
    print('--- DPU 读 种类=%d 次数=%d ---' % (len(dpur), sum(dpur.values())))
    for (pc,off),n in dpur.most_common(10): print('   pc=%08X 0x2080%04X n=%d' % (pc,off&0xFFFF,n))
    print('--- DPU 写 次数=%d 提交=%d ---' % (sum(dpuw.values()), dpuw.get(0x1C,0)))
    for d in cpu.router.devices:
        if hasattr(d,'frames'): print('   frames=%d commits=%d' % (len(d.frames), d.commits)); break
main()
