
import sys, time
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()
for n in (100000, 100400, 105000, 150000):
    cpu = Cpu(img, mode="strict", with_devices=True)
    t=time.time()
    st = cpu.run(entry=0x02000200, max_ins=n)
    print("%7d -> ins=%d pc=%s stop=%s err=%s  %.2fs" % (n, st["instructions"], st["pc"], st["stop_reason"], st["error"], time.time()-t), flush=True)
    print("     exc:", st["exceptions"]["counts"], st["exceptions"]["svc_numbers"], flush=True)
