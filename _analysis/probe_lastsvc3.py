
import sys, collections
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="discovery", with_devices=True)
cpu.exc.trace = []          # 让它一直记录（默认上限 4096）
st = cpu.run(max_ins=4000000)
print("svc numbers:", st["exceptions"]["svc_numbers"])
print("trace entries:", len(cpu.exc.trace))
print("last 30 (kind, num, lr):")
for kind, num, lr, cpsr, pc in cpu.exc.trace[-30:]:
    print("   %-5s #%-3s lr=0x%08X" % (kind, num, lr))
