# -*- coding: utf-8 -*-
"""v35 Phase A E1（只读时间盒）：0x0212A810 唤醒核心投递归因（P-cold / P-resume 各 20M 指令预算）。
依据 _analysis/m107_phase_a_scout.md §3 E1；只读镜像/检查点；不写检查点；不改引擎；运行前后校验资产 sha256/mtime。
偏差说明：为控制开销，调用上下文用 UC_HOOK_BLOCK 保留末 24 个基本块起点（不是逐指令 PC 环）；寄存器/SP 栈顶/CPSR 在事件入口完整捕获。
"""
import collections, hashlib, os, sys, time
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE)); AN = os.path.join(ROOT, '_analysis')
for p in (ROOT, AN):
    if p not in sys.path: sys.path.insert(0, p)
from unicorn import UC_HOOK_CODE, UC_HOOK_BLOCK, UC_HOOK_MEM_WRITE
from unicorn.arm_const import (UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3, UC_ARM_REG_R4,
                               UC_ARM_REG_R5, UC_ARM_REG_R6, UC_ARM_REG_R7, UC_ARM_REG_CPSR, UC_ARM_REG_SP,
                               UC_ARM_REG_LR, UC_ARM_REG_PC)
import profiles
IMAGE = os.path.join(AN, 'p0_image.bin'); CKPT = os.path.join(ROOT, '_checkpoints', 'boot.k3s')
EVENT = 0x0212A810; CONTROLS = {0x0212A6E0: 'api_6E0', 0x0212A7DC: 'post_7DC'}
BUDGET = int(os.environ.get('E1_BUDGET', '20000000'))
WALL = float(os.environ.get('E1_WALL', '115'))
DELIVER_2080001C = 0x2080001C

def digest(path):
    st = os.stat(path); h = hashlib.sha256()
    with open(path, 'rb') as f:
        for b in iter(lambda: f.read(1048576), b''): h.update(b)
    return h.hexdigest(), st.st_size, st.st_mtime_ns

def u32(uc, addr):
    try: return int.from_bytes(bytes(uc.mem_read(addr, 4)), 'little')
    except Exception: return None

before = {p: digest(p) for p in (IMAGE, CKPT)}
print('E1 start budget_per_arm=%d wall_s=%.0f' % (BUDGET, WALL))
for p, d in before.items(): print('  asset %s sha256=%s mtime_ns=%d' % (os.path.basename(p), d[0], d[2]))

def arm(name):
    cpu, prof = profiles.build(name)
    start_ins = cpu.ins; ticks0 = cpu.timer_ticks; target = start_ins + BUDGET
    entry = cpu.mu.reg_read(UC_ARM_REG_PC) if prof['start'] == 'checkpoint' else profiles.RESET_ENTRY
    ring = collections.deque(maxlen=24); st = {'n': 0, 'events': [], 'by_pair': collections.Counter(), 'by_mask': collections.Counter(),
        'by_handle': collections.Counter(), 'by_mode': collections.Counter(), 'by_ctrl': collections.Counter(),
        'target_hits': 0, 'writes_2080001C': 0, 'wall_hit': False, 'stop': '', 'event_control_ring': []}
    def on_block(u, address, size, user):
        ring.append(address)
    def on_event(u, address, size, user):
        r0 = u.reg_read(UC_ARM_REG_R0) & 0xFFFFFFFF; r1 = u.reg_read(UC_ARM_REG_R1) & 0xFFFFFFFF
        r2 = u.reg_read(UC_ARM_REG_R2) & 0xFFFFFFFF; r3 = u.reg_read(UC_ARM_REG_R3) & 0xFFFFFFFF
        r4 = u.reg_read(UC_ARM_REG_R4) & 0xFFFFFFFF; r5 = u.reg_read(UC_ARM_REG_R5) & 0xFFFFFFFF
        r6 = u.reg_read(UC_ARM_REG_R6) & 0xFFFFFFFF; r7 = u.reg_read(UC_ARM_REG_R7) & 0xFFFFFFFF
        lr = u.reg_read(UC_ARM_REG_LR) & 0xFFFFFFFF; sp = u.reg_read(UC_ARM_REG_SP) & 0xFFFFFFFF
        cpsr = u.reg_read(UC_ARM_REG_CPSR) & 0xFFFFFFFF; mode = cpsr & 0x1F
        try: words = [u32(u, sp + 4 * i) for i in range(8)]
        except Exception: words = []
        rec = {'ins': cpu.ins, 'tick': cpu.timer_ticks, 'r0': r0, 'r1': r1, 'r5': r5, 'lr': lr, 'sp': sp, 'cpsr': cpsr, 'mode': mode, 'stack': words, 'ring': list(ring)}
        st['events'].append(rec)
        st['by_pair'][(r1 & 0xFFFFFFFF, r5 & 0xFFFFFFFF)] += 1
        st['by_mask'][r5 & 0xFFFFFFFF] += 1; st['by_handle'][r1 & 0xFFFFFFFF] += 1; st['by_mode'][mode] += 1
        if r1 in (105, 106, 107): st['target_hits'] += 1
    def on_ctrl(u, address, size, user): st['by_ctrl'][CONTROLS[address]] += 1
    def on_commit(u, access, address, size, value, user):
        if address <= DELIVER_2080001C < address + size: st['writes_2080001C'] += 1
    hb = cpu.mu.hook_add(UC_HOOK_BLOCK, on_block)
    he = cpu.mu.hook_add(UC_HOOK_CODE, on_event, begin=EVENT, end=EVENT)
    hcs = [cpu.mu.hook_add(UC_HOOK_CODE, on_ctrl, begin=a, end=a) for a in CONTROLS]
    hw = cpu.mu.hook_add(UC_HOOK_MEM_WRITE, on_commit, begin=DELIVER_2080001C, end=DELIVER_2080001C + 3)
    t0 = time.perf_counter(); guard = 0
    try:
        while cpu.ins < target and guard < 200:
            guard += 1; cpu._stop_reason = ''
            cpu.run(entry=entry, max_ins=target)
            entry = cpu.mu.reg_read(UC_ARM_REG_PC)
            if time.perf_counter() - t0 > WALL: st['wall_hit'] = True; break
            if cpu._stop_reason in ('uc-error', 'strict-unknown-access', 'strict-noexec', 'guard'): break
            if cpu._stop_reason == 'idle-wfi': break
    except Exception as e:
        st['stop'] = 'exception:%r' % (e,)
    wall = time.perf_counter() - t0; st['stop'] = st['stop'] or cpu._stop_reason or 'max-ins'
    hb = cpu.mu.hook_del(hb); cpu.mu.hook_del(he); [cpu.mu.hook_del(h) for h in hcs]; cpu.mu.hook_del(hw)
    executed = cpu.ins - start_ins
    print('\n=== E1 arm %s ===' % name)
    print('  start_ins=%d ticks0=%d target=%d executed=%d ticks_end=%d wall=%.1fs wall_hit=%s stop=%r guard=%d' % (start_ins, ticks0, target, executed, cpu.timer_ticks, wall, st['wall_hit'], st['stop'], guard))
    print('  N_deliver=%d target_105_106_107_hits=%d writes_2080001C=%d controls=%r' % (len(st['events']), st['target_hits'], st['writes_2080001C'], dict(st['by_ctrl'])))
    print('  by_mask(r5)(top): %r' % ([(hex(m), n) for m, n in st['by_mask'].most_common(12)],))
    print('  by_handle(r1)(top): %r' % ([(hex(h), n) for h, n in st['by_handle'].most_common(12)],))
    print('  by_pair(handle=r1,mask=r5)(top): %r' % ([(hex(h), hex(m), n) for (h, m), n in st['by_pair'].most_common(12)],))
    print('  modes(CPSR&MASK): %r' % ({hex(k): v for k, v in st['by_mode'].items()},))
    non_tick = [e for e in st['events'] if e['r5'] != 0x2]   # tick=mask 0x02; r1=handle(128)
    tick_del = len(st['events']) - len(non_tick)
    print('  tick_deliveries(mask=0x02)=%d' % tick_del)
    print('  by_pair(handle=r1,mask=r5)(all): %r' % ([(hex(h), hex(m), n) for (h, m), n in st['by_pair'].most_common(12)],))
    print('  non_tick_deliveries=%d' % len(non_tick))
    for e in non_tick[:8]:
        print('    non_tick ins=%d tick=%d handle(r1)=0x%X mask(r5)=0x%X r0=0x%X lr=0x%X sp=0x%X mode=0x%X stack=%r ring=%r' % (
            e['ins'], e['tick'], e['r1'], e['r5'], e['r0'], e['lr'], e['sp'], e['mode'], e['stack'][:6], [hex(a) for a in e['ring']]))
    print('  first_events:')
    for e in st['events'][:4]:
        print('    ins=%d tick=%d handle(r1)=0x%X mask(r5)=0x%X r0=0x%X lr=0x%X sp=0x%X cpsr=0x%08X stack_top=%r ring=%r' % (
            e['ins'], e['tick'], e['r1'], e['r5'], e['r0'], e['lr'], e['sp'], e['cpsr'], e['stack'][:5], [hex(a) for a in e['ring']]))
    print('  end_bitmaps 105/106/107+0x1C=%r,%r,%r [0x2080001C]=%r' % (u32(cpu.mu, 0x40A02508 + 0x1C), u32(cpu.mu, 0x40A02528 + 0x1C), u32(cpu.mu, 0x40A02548 + 0x1C), u32(cpu.mu, DELIVER_2080001C)))
    return {'name': name, 'executed': executed, 'wall': wall, 'stop': st['stop'], 'N': len(st['events']), 'target_hits': st['target_hits'], 'non_tick': len(non_tick), 'ticks_end': cpu.timer_ticks}

arms = [a for a in (sys.argv[1:] or ['P-cold', 'P-resume']) if a]
outs = []
for a in arms:
    try: outs.append(arm(a))
    except Exception as e: print('ARM_FAILED %s: %r' % (a, e))
print('\n=== E1 SUMMARY ===')
for o in outs: print('  %r' % (o,))
after = {p: digest(p) for p in (IMAGE, CKPT)}
for p in before: print('  asset_after %s unchanged=%s' % (os.path.basename(p), before[p] == after[p]))
print('ASSET_UNCHANGED=%s' % (before == after))
