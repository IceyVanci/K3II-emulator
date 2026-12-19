# -*- coding: utf-8 -*-
"""v35 Phase A E3（只读时间盒；宿主强制投位反事实，不是自然调度）：P-resume + post_event(105,0x04)/(106,0x01)/(107,0x01) 后观察上传/提交/14站点。
依据 _analysis/m107_phase_a_scout.md §3 E3；对照臂不注入；不写检查点/镜像/引擎；前后校验资产 sha256/mtime。
"""
import collections, hashlib, os, sys, time
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE)); AN = os.path.join(ROOT, '_analysis')
for p in (ROOT, AN):
    if p not in sys.path: sys.path.insert(0, p)
from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_WRITE
from unicorn.arm_const import UC_ARM_REG_PC, UC_ARM_REG_SP, UC_ARM_REG_CPSR
import profiles
from k3ii.host.probe import GuestCall
IMAGE = os.path.join(AN, 'p0_image.bin'); CKPT = os.path.join(ROOT, '_checkpoints', 'boot.k3s')

WATCH = {
    0x0282AC54: 'draw_string', 0x0282A940: 'glyph_blit', 0x025C97BC: 'draw_caller_A', 0x0269F4DC: 'draw_caller_B',
    0x0283EE6C: 'draw_caller_C', 0x02862900: 'draw_caller_D', 0x02752FA4: 'present_shell', 0x02752074: 'present_body',
    0x02795764: 'commit_wrapper', 0x024B73C0: 'api_upload', 0x024F41A8: 'drv_upload', 0x024F4ABC: 'pump',
    0x0209C02C: 'key_poll', 0x0209C720: 'keypad_collapse',
    0x024F4D14: 'layer_upload_4D14', 0x024F4D40: 'layer_upload_4D40', 0x024F3C20: 'disp_3C20',
    0x02714B74: 'present_ctor', 0x02714DB0: 'present_4DB0', 0x02714D8C: 'layer_present_4D8C',
}
UI14 = list(WATCH)[:14]

def digest(path):
    st = os.stat(path); h = hashlib.sha256()
    with open(path, 'rb') as f:
        for b in iter(lambda: f.read(1048576), b''): h.update(b)
    return h.hexdigest(), st.st_size, st.st_mtime_ns

def u32(uc, addr):
    try: return int.from_bytes(bytes(uc.mem_read(addr, 4)), 'little')
    except Exception: return None

def u8(uc, addr):
    try: return int.from_bytes(bytes(uc.mem_read(addr, 1)), 'little')
    except Exception: return None

def arm(label, inject, budget, wall_limit):
    cpu, prof = profiles.build('P-resume')
    uc = cpu.mu; r32 = lambda a: u32(uc, a)
    pc0 = uc.reg_read(UC_ARM_REG_PC); cpu._stop_reason = ''
    tcb = lambda slot: 0x409F8008 + slot * 0xF0
    print('=== E3 arm %s (inject=%s) budget=%d wall=%.0fs ===' % (label, inject, budget, wall_limit))
    print('  PRE ticks=%d ins=%d pc=0x%08X cpsr=0x%08X sp=0x%08X' % (cpu.timer_ticks, cpu.ins, pc0, uc.reg_read(UC_ARM_REG_CPSR), uc.reg_read(UC_ARM_REG_SP)))
    print('  PRE slot65/66/67 state=%r wait=%r bitmaps+0x1C=%r' % ([u8(uc, tcb(s) + 0x3B) for s in (65, 66, 67)], [r32(tcb(s) + 0x4C) for s in (65, 66, 67)], [r32(0x40A02508 + 0x1C), r32(0x40A02528 + 0x1C), r32(0x40A02548 + 0x1C)]))
    post = []
    if inject:
        gc = GuestCall(cpu)
        for handle, bits in ((105, 0x04), (106, 0x01), (107, 0x01)):
            ok = gc.post_event(handle, bits)
            post.append((handle, bits, ok, r32(0x40A02508 + 28 + (handle - 105) * 0x20), u8(uc, tcb(65 + (handle - 105)) + 0x3B)))
        # 恢复 GuestCall 临时关闭的定时器/中断配置，准备继续固件自然运行（不是真机；宿主反事实）。
        cpu.timer_enable = bool(prof['timer']); cpu.timer_irq = prof['timer_irq']; cpu.irq_period = prof['irq_period']; cpu.irq_number = prof['irq_number']; cpu.irq_start = cpu.ins + 500_000
    print('  POST_VERIFY %r' % (post,))
    print('  POST bitmaps+0x1C=%r slot states=%r' % ([r32(0x40A02508 + 0x1C), r32(0x40A02528 + 0x1C), r32(0x40A02548 + 0x1C)], [u8(uc, tcb(s) + 0x3B) for s in (65, 66, 67)]))
    hits = {a: [0, None] for a in WATCH}
    def mk(a):
        def cb(u, address, size, user):
            h = hits[a]; h[0] += 1
            if h[1] is None: h[1] = cpu.ins
        return cb
    hooks = [uc.hook_add(UC_HOOK_CODE, mk(a), begin=a, end=a) for a in WATCH]
    regions = {
        'DPU': [0x20800000, 0x20830000], 'LAYER_A': [0x404A7820, 0x404A78A0], 'LAYER_B': [0x404A7900, 0x404A7980],
        'DISP_STATE': [0x4041E878, 0x4041E8D0], 'DESCRIPTOR': [0x40B6280C, 0x40B6282C],
    }
    rec_counts = {k: 0 for k in regions}; dpu_offsets = collections.Counter(); disp_vals = {}; desc_first = []
    def on_dpu(u, access, address, size, value, user):
        rec_counts['DPU'] += 1; off = address - 0x20800000; dpu_offsets[off] += 1
    hooks.append(uc.hook_add(UC_HOOK_MEM_WRITE, on_dpu, begin=0x20800000, end=0x20830000 - 1))
    def mk_mem(name):
        def cb(u, access, address, size, value, user):
            rec_counts[name] += 1
            if name == 'DISP_STATE' and len(disp_vals) < 24: disp_vals[address - 0x4041E878] = value & 0xFFFFFFFF
            if name == 'DESCRIPTOR' and len(desc_first) < 12: desc_first.append((cpu.ins, address, value & 0xFFFFFFFF))
        return cb
    for name in ('LAYER_A', 'LAYER_B', 'DISP_STATE', 'DESCRIPTOR'):
        lo, hi = regions[name]; hooks.append(uc.hook_add(UC_HOOK_MEM_WRITE, mk_mem(name), begin=lo, end=hi - 1))
    target = cpu.ins + budget; entry = pc0; t0 = time.perf_counter(); wall_hit = False; guard = 0; stop = ''
    try:
        while cpu.ins < target and guard < 500:
            guard += 1; cpu._stop_reason = ''
            chunk_target = min(target, cpu.ins + 200_000)
            cpu.run(entry=entry, max_ins=chunk_target)
            entry = uc.reg_read(UC_ARM_REG_PC)
            if time.perf_counter() - t0 > wall_limit: wall_hit = True; break
            if cpu._stop_reason in ('uc-error', 'strict-unknown-access', 'strict-noexec', 'guard'): stop = cpu._stop_reason; break
            if cpu._stop_reason and cpu.ins < chunk_target and cpu._stop_reason != 'max-instructions':
                # idle-wfi 等：若固件主动 idle，视为自然停止；记录。
                if cpu._stop_reason == 'idle-wfi': stop = 'idle-wfi'; break
    except Exception as e: stop = 'exception:%r' % (e,)
    wall = time.perf_counter() - t0
    for h in hooks: uc.hook_del(h)
    ui_hits = sum(hits[a][0] for a in UI14)
    summary = {
        'arm': label, 'inject': inject, 'executed': cpu.ins - (target - budget), 'wall': round(wall, 2), 'wall_hit': wall_hit, 'stop': stop or cpu._stop_reason or 'max-ins',
        'POST_VERIFY': post, 'COMMIT_WRITES_2080001C': dpu_offsets.get(0x1C, 0), 'DPU_0x20800500_WRITES': dpu_offsets.get(0x500, 0),
        'LAYER_UPLOAD_4D14_HITS': hits[0x024F4D14][0], 'LAYER_UPLOAD_4D40_HITS': hits[0x024F4D40][0],
        'UI14_HITS_TOTAL': ui_hits, 'UI14_per_site': {('%08X' % a): hits[a][0] for a in UI14 if hits[a][0]},
        'DRV_UPLOAD_HITS': hits[0x024F41A8][0], 'API_UPLOAD_HITS': hits[0x024B73C0][0], 'DRAW_STRING_HITS': hits[0x0282AC54][0],
        'PRESENT_CTOR_HITS': hits[0x02714B74][0], 'ALL_WATCH': {('%08X' % a): hits[a][0] for a in WATCH if hits[a][0]},
        'writes': rec_counts, 'dpu_offsets_top': [('%X' % k, v) for k, v in dpu_offsets.most_common(12)],
        'DISPLAY_HANDLE_4041E87C': r32(0x4041E87C), 'DESCRIPTOR_first12': desc_first,
        'TCB_FINAL_65_66_67_state': [u8(uc, tcb(s) + 0x3B) for s in (65, 66, 67)],
        'TCB_FINAL_65_66_67_wait': [r32(tcb(s) + 0x4C) for s in (65, 66, 67)],
        'bitmaps_final_plus1C': [r32(0x40A02508 + 0x1C), r32(0x40A02528 + 0x1C), r32(0x40A02548 + 0x1C)],
        'TICKS_END': cpu.timer_ticks, 'INS_END': cpu.ins,
        'DISP_STATE_WRITES_by_off': {('%X' % k): v for k, v in list(disp_vals.items())[:16]},
    }
    print('  SUMMARY %r' % (summary,))
    positive = bool(summary['COMMIT_WRITES_2080001C'] or summary['LAYER_UPLOAD_4D14_HITS'] or summary['LAYER_UPLOAD_4D40_HITS'] or ui_hits or summary['DRAW_STRING_HITS'] or (summary['DISPLAY_HANDLE_4041E87C'] not in (0xFFFFFFFF, None)))
    print('  ARM_VERDICT=%s' % ('POSITIVE' if positive else 'NEGATIVE'))
    return summary

before = {p: digest(p) for p in (IMAGE, CKPT)}
for p, d in before.items(): print('  asset %s sha256=%s mtime_ns=%d' % (os.path.basename(p), d[0], d[2]))
mode = sys.argv[1] if len(sys.argv) > 1 else 'both'
res = []
if mode in ('control', 'both'):
    res.append(arm('control_no_inject', False, int(os.environ.get('E3_CONTROL_BUDGET', '10000000')), float(os.environ.get('E3_CONTROL_WALL', '90'))))
if mode in ('test', 'both'):
    res.append(arm('test_post_105_106_107', True, int(os.environ.get('E3_TEST_BUDGET', '20000000')), float(os.environ.get('E3_TEST_WALL', '120'))))
after = {p: digest(p) for p in (IMAGE, CKPT)}
print('E3_VERDICTS %r' % ([('POSITIVE' if (r['COMMIT_WRITES_2080001C'] or r['LAYER_UPLOAD_4D14_HITS'] or r['LAYER_UPLOAD_4D40_HITS'] or r['UI14_HITS_TOTAL'] or r['DRAW_STRING_HITS'] or r['DISPLAY_HANDLE_4041E87C'] not in (0xFFFFFFFF, None)) else 'NEGATIVE') for r in res],))
print('ASSET_UNCHANGED=%s' % (before == after))
