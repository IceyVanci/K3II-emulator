
import sys
sys.path.insert(0, ".")
import unicorn
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()
c = Cpu(img, mode="strict", with_devices=True)
c.timer_enable = True
watch = {
    0x022ED738: "master init 最后一步(bl 0x025D5CBC)",
    0x022ED744: "master init 结尾(bl 0x022ED43C)",
    0x022ED748: "master init 返回(r0=1)",
    0x022ED74C: "master init pop",
    0x022ED700: "master init 入口",
    0x022E7BA4: "INIT 入口第一句",
    0x02614468: "EMTsk recv 调用点",
}
hit = {}
def on_code(uc, a, s, u):
    if a in watch and a not in hit:
        hit[a] = c.ins
c.mu.hook_add(unicorn.UC_HOOK_CODE, on_code)
s = c.run(max_ins=1_140_000_000)
print("ins=%d stop=%s" % (s["instructions"], s["stop_reason"]))
for a, name in watch.items():
    print("   0x%08X  %-42s %s" % (a, name, ("ins=%d" % hit[a]) if a in hit else "未执行"))
