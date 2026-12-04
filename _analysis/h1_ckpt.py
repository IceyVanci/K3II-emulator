
import sys, time, pathlib
sys.path.insert(0,".")
from k3ii.engine.cpu import Cpu
from k3ii.engine import snapshot as S

img=open("_analysis/p0_image.bin","rb").read()
N=1_140_000_000
d=pathlib.Path("_checkpoints"); d.mkdir(exist_ok=True)
t0=time.time()
c=Cpu(img,mode="strict",with_devices=True,track_pages=True)
c.timer_enable=True
c.run(max_ins=N)
t1=time.time()
print("跑到 %d: %.1f s  ins=%d stop=%s" % (N, t1-t0, c.ins, c._stop_reason), flush=True)
snap=S.save(c,label="boot-complete")
n=S.write(str(d/"boot.k3s"), snap)
t2=time.time()
print("快照: %d 页 %.2f MB -> 文件 %.2f MB, 用时 %.2f s" % (
    len(snap.pages), sum(len(v) for v in snap.pages.values())/1048576,
    n/1048576, t2-t1), flush=True)
t3=time.time()
c2,sec=S.restore(img, S.read(str(d/"boot.k3s")), mode="strict", with_devices=True)
print("恢复: %.2f s  自证差异=%d" % (sec, len(S.verify(c2, snap))), flush=True)
