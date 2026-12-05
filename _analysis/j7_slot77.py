# -*- coding: utf-8 -*-
# 甲-6：槽 77 的任务体在整场启动里到底有没有被执行过？（直接钩它的 run 入口）
import sys, os, json, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_PC
from k3ii.engine.cpu import Cpu
rows = json.load(open(os.path.join(here, 'task_classes.json'), encoding='utf-8'))
runs = {}
for r in rows:
    for s in r['slots']:
        runs[s] = (r['cls'], int(r['run'], 16), int(r['run_raw'], 16))
print('槽 77 的类：%s' % (runs.get(77),))
watch_entries = [runs[77][1], runs[77][2]]
img = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
cpu = Cpu(img, mode='strict', with_devices=True); cpu.timer_enable = True
hits = collections.Counter(); first = {}
def on_c(u, address, size, user):
    hits[address] += 1
    if address not in first: first[address] = (cpu.ins, cpu.timer_ticks)
for a in set(watch_entries):
    cpu.mu.hook_add(UC_HOOK_CODE, on_c, begin=a, end=a)
cpu._stop_reason = ''
cpu.run(entry=0x02000200, max_ins=1_150_000_000)
print('')
print('槽 77 的任务体入口执行次数：')
for a in set(watch_entries):
    f = first.get(a)
    print('   0x%08X : %d 次  %s' % (a, hits.get(a, 0), ('首次 ins=%d t=%d' % f) if f else ''))
print('')
# 对照组：那 5 个确实被派发过的槽
for s in (66, 67, 69, 73, 18, 19):
    if s not in runs: continue
    print('   对照 槽 %2d (%s) run=0x%08X' % (s, runs[s][0], runs[s][1]))
