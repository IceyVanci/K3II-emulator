
# -*- coding: utf-8 -*-
"""m19_startup —— D 线（R18 启动时间）：把「打开界面」的 1.3 s 拆开，看还有没有可省的部分。"""
import os, sys, time
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
os.chdir(ROOT); sys.path.insert(0, ROOT)
from k3ii.engine import snapshot as S
IMG=os.path.join(HERE,"p0_image.bin"); CKPT=os.path.join(ROOT,"_checkpoints","boot.k3s")

t=time.time(); image=open(IMG,"rb").read(); t_img=time.time()-t
t=time.time(); snap=S.read(CKPT); t_snap=time.time()-t
t=time.time(); cpu,_=S.restore(image, snap, mode="strict", with_devices=True); t_rest=time.time()-t
cpu.timer_enable=True; cpu._stop_reason=""
t=time.time(); cpu.resume(cpu.ins+200_000); t_run=time.time()-t
print("镜像读取        %.2fs（%d MiB）" % (t_img, len(image)//2**20))
print("快照反序列化    %.2fs（文件 %d KiB）" % (t_snap, os.path.getsize(CKPT)//1024))
print("恢复（含建机）  %.2fs" % t_rest)
print("推进 200k 条    %.2fs" % t_run)
print("合计            %.2fs" % (t_img+t_snap+t_rest+t_run))
print()
print("快照里的键：", sorted(snap.keys())[:10], "…共 %d 个" % len(snap))
for k in ("ins","timer_ticks"):
    if k in snap: print("  %s = %s" % (k, snap[k]))
