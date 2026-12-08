# -*- coding: utf-8 -*-
# M8-B1：用 k3ii/host/display_bringup.py 复现「上电 + 出帧」
import sys, os
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from k3ii.engine import snapshot as S
from k3ii.host.display_bringup import DisplayBringup
IMG = os.path.join(here,'p0_image.bin'); SNAP = os.path.join(root,'_checkpoints','boot.k3s')
cpu, _ = S.restore(open(IMG,'rb').read(), S.read(SNAP), mode='strict', with_devices=True)
cpu.timer_enable = True
cpu.resume(cpu.ins + 200_000)
b = DisplayBringup(cpu)
res = b.bring_up()
print('ok=%s' % res['ok'], res.get('reason',''))
for k, v in res.get('steps', {}).items():
    print('  %-10s -> %s' % (k, ('%08X' % v) if v is not None else 'None'))
print('  state   : %s' % ' '.join('%08X' % (x if x is not None else 0) for x in res.get('state', [])))
print('  能力    : %s' % (res.get('capacity'),))
print('  提交/帧 : %s / %s   上传写=%s 展开写=%s' % (res.get('commits'), res.get('frames'), res.get('upload_writes'), res.get('expand_writes')))
if res.get('frames'):
    out = os.path.join(here, 'frame_bringup.png')
    w, h = b.render_png(out, 0, scale=2)
    print('  已导出 %s (%d x %d)' % (out, w, h))
