
import sys
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
img=open("_analysis/p0_image.bin","rb").read()
for irq in (27,29,48):
    c=Cpu(img,mode="strict",with_devices=True); c.timer_enable=True
    c.run(max_ins=20_000_000)
    clk=c.router.find(0xF8100000)
    before=clk.word(0x10C)
    c.raise_irq(irq)
    after=clk.word(0x10C)
    print("irq %2d  IC status before=%08X  after=%08X   bit%d in after? %s" % (
        irq, before, after, irq, bool(after>>irq & 1)))
print()
print("  说明：0x10C 是 IRQ_STATUS。若注入 27/48 会置位而 29 不会，")
print("  则 29 的注入路径与引擎正常定时器路径不一致——这是引擎缺口，不是固件行为。")
