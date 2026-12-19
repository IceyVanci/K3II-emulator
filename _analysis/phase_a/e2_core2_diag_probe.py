# -*- coding: utf-8 -*-
"""v35 Phase A E2（只读时间盒，诊断模式非真机语义）：C-Core 2,000,000 条服务/事件/显示/按键副作用探针。
依据 _analysis/m107_phase_a_scout.md §3 E2；组合 m24_core1_services.py 与 m27a_sctlr.py 的模式；
不写任何文件（stdout 重定向由调用者）；不改镜像/检查点/引擎；运行前后校验资产 sha256/mtime。
"""
import hashlib, os, sys, time
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))   # refs -> _analysis -> repo
AN = os.path.join(ROOT, '_analysis')
for p in (ROOT, AN):
    if p not in sys.path: sys.path.insert(0, p)
from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_WRITE
from unicorn.arm_const import UC_ARM_REG_PC, UC_ARM_REG_CPSR, UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_LR
from k3ii.engine.cpu import Cpu
from k3ii.engine import secondcore as SC2
IMAGE = os.path.join(AN, 'p0_image.bin'); CKPT = os.path.join(ROOT, '_checkpoints', 'boot.k3s')
RESET, HANDOFF, SPIN_LD = 0x02000200, 0xC0001FFC, 0x02000424
BUDGET = 2_000_000

def digest(path):
    st = os.stat(path)
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for b in iter(lambda: f.read(1048576), b''): h.update(b)
    return h.hexdigest(), st.st_size, st.st_mtime_ns

def u32(uc, addr):
    try: return int.from_bytes(bytes(uc.mem_read(addr, 4)), 'little')
    except Exception: return None

before = {p: digest(p) for p in (IMAGE, CKPT)}
print('E2 start (diagnostic skip SCTLR; NOT natural scheduling)')
for p, d in before.items(): print('  asset %s sha256=%s size=%d mtime_ns=%d' % (os.path.basename(p), d[0], d[1], d[2]))

PC_WATCH = {
    # service
    0x02135628: 'REG_API', 0x0213534C: 'STUB_FILL', 0x02134DD4: 'REG_IMPL',
    # event
    0x0212A810: 'WAKE_CORE', 0x0212A7DC: 'POST_EVENT', 0x0212A6E0: 'EVENT_HELPER',
    # display/UI
    0x02714B74: 'PRESENT_CTOR', 0x02714E1C: 'PRESENT_1E1C', 0x02714DB0: 'PRESENT_4DB0',
    0x02714D8C: 'LAYER_PRESENT', 0x02795764: 'COMMIT_WRAP', 0x024B73C0: 'API_UPLOAD',
    0x024F41A8: 'DRV_UPLOAD', 0x024F4D14: 'LAYER_UPLOAD', 0x0282AC54: 'DRAW_STRING',
    0x024F3100: 'DISP_INIT', 0x024F320C: 'DISP_SETMODE',
    # key
    0x010026D8: 'KEY_SUB_SAMPLE', 0x0209C02C: 'KEY_POLL', 0x0209C720: 'KEY_COLLAPSE',
    # milestones
    0x02020100: 'MS_CORE2_MAIN', 0x020214FC: 'MS_COPY_DONE', 0x0100F3A8: 'MS_THUNK',
    0x3C: 'MS_LOW_3C', 0x40: 'MS_LOW_40', 0x0100F564: 'MS_SRAM_LOOP',
}
REGIONS = [
    ('SERVICE_TABLE', 0x40A08000, 0x40A0C000),
    ('EVENT_TABLE_A', 0x40A01808, 0x40A01808 + 0x1A40),
    ('EVENT_TABLE_B', 0x40A03808, 0x40A03808 + 44 * 0x28),
    ('DISPLAY_STATE', 0x4041E878, 0x4041E8D0),
    ('DESCRIPTOR', 0x40B6280C, 0x40B6280C + 0x20),
]

img = open(IMAGE, 'rb').read()
host = Cpu(img); host.timer_enable = False
got = {'v': None}
def on_handoff(u, access, address, size, value, user):
    if address <= HANDOFF < address + size and value: got['v'] = value & 0xFFFFFFFF
hh = host.mu.hook_add(UC_HOOK_MEM_WRITE, on_handoff)
host.run(entry=RESET, max_ins=700_000)
host.mu.hook_del(hh)
print('  host handoff=0x%08X' % (got['v'] or 0))

host2 = Cpu(img); host2.timer_enable = False
sc = SC2.SecondCore(host2, entry=RESET, sp=0xC0008000, svc_entry='lr_pc')
uc = sc.uc
st = {'n': 0, 'spin': 0, 'del': False, 'skip': 0, 'hit': {}, 'first': {}, 'regions': {name: [0, []] for name, _, _ in REGIONS}, 'key_r0': [], 'last': None}
BUDGET_HOOK = int(os.environ.get('E2_BUDGET', BUDGET))

def on_code(u, address, size, user):
    st['n'] += 1; st['last'] = address
    if address == SPIN_LD:
        st['spin'] += 1
        if not st['del'] and st['spin'] >= 2:
            u.mem_write(HANDOFF, got['v'].to_bytes(4, 'little')); st['del'] = True
    if address == 0x020B4D44:
        st['skip'] += 1
        u.reg_write(UC_ARM_REG_PC, 0x020B4D48)
        return
    name = PC_WATCH.get(address)
    if name is not None:
        d = st['hit'].setdefault(name, {'hits': 0, 'first_ins': st['n']})
        d['hits'] += 1
        if name == 'KEY_SUB_SAMPLE' and len(st['key_r0']) < 4:
            st['key_r0'].append((st['n'], u.reg_read(UC_ARM_REG_R0) & 0xFFFFFFFF, u.reg_read(UC_ARM_REG_R1) & 0xFFFFFFFF))
    if st['n'] >= BUDGET_HOOK: u.emu_stop()

def mk_mem(name):
    def cb(u, access, address, size, value, user):
        rec = st['regions'][name]; rec[0] += 1
        if len(rec[1]) < 10: rec[1].append((st['n'], u.reg_read(UC_ARM_REG_PC) & 0xFFFFFFFF, address, value & 0xFFFFFFFF))
    return cb

hcode = uc.hook_add(UC_HOOK_CODE, on_code)
for name, lo, hi in REGIONS:
    uc.hook_add(UC_HOOK_MEM_WRITE, mk_mem(name), begin=lo, end=hi - 1)

t0 = time.perf_counter(); chunks = 0; reason = None; guard = None
sc.reset(); uc.reg_write(UC_ARM_REG_PC, RESET); sc.pc = RESET
try:
    while st['n'] < BUDGET_HOOK:
        r = sc.run(max_ins=min(100_000, BUDGET_HOOK - st['n']), timeout_s=60.0)
        chunks += 1; reason = r.get('reason'); guard = r.get('guard')
        if reason != 'count' or guard: break
except Exception as e:
    reason = 'exception:%r' % (e,)
dt = time.perf_counter() - t0
pc = uc.reg_read(UC_ARM_REG_PC) & 0xFFFFFFFF; cpsr = uc.reg_read(UC_ARM_REG_CPSR) & 0xFFFFFFFF
print('  executed=%d chunks=%d reason=%r guard=%r wall=%.2fs last_pc=0x%08X CPSR=0x%08X' % (st['n'], chunks, reason, guard, dt, pc, cpsr))
print('  spin=%d handoff_delivered=%s sctlr_skips=%d' % (st['spin'], st['del'], st['skip']))
print('  SVC=%r skips=%r' % (dict(sc.svc), getattr(sc, 'skips', None)))
print('  milestones/pc hits:')
for name, d in sorted(st['hit'].items(), key=lambda kv: kv[1]['first_ins']):
    print('    %-18s hits=%-5d first_ins=%d' % (name, d['hits'], d['first_ins']))
print('  memory write regions:')
for name, _, _ in REGIONS:
    rec = st['regions'][name]; print('    %-14s writes=%d' % (name, rec[0]))
    for item in rec[1][:3]: print('        ins=%d pc=0x%08X addr=0x%08X val=0x%08X' % item)
print('  key_sub_sample r0/r1=%r' % (st['key_r0'],))
print('  state: [0x4041E87C]=%r bitmaps 105/106/107+0x1C=%r,%r,%r res0x40006944=%r' % (
    u32(uc, 0x4041E87C), u32(uc, 0x40A02508 + 0x1C), u32(uc, 0x40A02528 + 0x1C), u32(uc, 0x40A02548 + 0x1C),
    [u32(uc, 0x40006944 + 4 * i) for i in range(4)]))

conv = {}
for name, label in [('REG_API', 'REG_API_HITS'), ('STUB_FILL', 'STUB_FILL_HITS'), ('WAKE_CORE', 'WAKE_CORE_HITS'),
                    ('POST_EVENT', 'POST_EVENT_HITS'), ('KEY_SUB_SAMPLE', 'KEY_SUB_SAMPLE_HITS'),
                    ('KEY_POLL', 'KEY_POLL_HITS'), ('KEY_COLLAPSE', 'KEY_COLLAPSE_HITS')]:
    conv[label] = st['hit'].get(name, {}).get('hits', 0)
conv['SERVICE_TABLE_WRITES'] = st['regions']['SERVICE_TABLE'][0]
conv['EVENT_TABLE_WRITES'] = st['regions']['EVENT_TABLE_A'][0] + st['regions']['EVENT_TABLE_B'][0]
conv['DISPLAY_HITS'] = sum(st['hit'].get(n, {}).get('hits', 0) for n in ['PRESENT_CTOR', 'PRESENT_1E1C', 'PRESENT_4DB0', 'LAYER_PRESENT', 'COMMIT_WRAP', 'API_UPLOAD', 'DRV_UPLOAD', 'LAYER_UPLOAD', 'DRAW_STRING', 'DISP_INIT', 'DISP_SETMODE'])
conv['DISPLAY_STATE_WRITES'] = st['regions']['DISPLAY_STATE'][0]
conv['DESCRIPTOR_WRITES'] = st['regions']['DESCRIPTOR'][0]
conv['KEY_SAMPLE_HITS'] = conv['KEY_SUB_SAMPLE_HITS'] + conv['KEY_POLL_HITS'] + conv['KEY_COLLAPSE_HITS']
conv['milestones'] = {k: st['hit'][k]['first_ins'] for k in ['MS_CORE2_MAIN', 'MS_COPY_DONE', 'MS_THUNK', 'MS_LOW_3C', 'MS_LOW_40', 'MS_SRAM_LOOP'] if k in st['hit']}
print('E2_SUMMARY ' + repr(conv))
positive = bool(conv['REG_API_HITS'] or conv['SERVICE_TABLE_WRITES'] or conv['EVENT_TABLE_WRITES'] or conv['WAKE_CORE_HITS'] or conv['DISPLAY_HITS'] or (conv['KEY_SUB_SAMPLE_HITS'] and any(r0 for _, r0, _ in st['key_r0'])))
print('E2_VERDICT=%s' % ('POSITIVE' if positive else 'NEGATIVE'))
after = {p: digest(p) for p in (IMAGE, CKPT)}
for p in before: print('  asset_after %s unchanged=%s' % (os.path.basename(p), before[p] == after[p]))
print('ASSET_UNCHANGED=%s' % (before == after))
