
import os, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
for p in (ROOT,HERE):
    if p not in sys.path: sys.path.insert(0,p)
import profiles
from k3ii.host.fwtext import FirmwareText, WHITE, GREEN, ORANGE, renderable
cpu,_=profiles.build("P-resume")
ft=FirmwareText(cpu, stride=320)
print("不可渲染字符：", renderable("PENTAX K-3 II ISO 400"))
buf=ft.draw("PENTAX K-3 II", 0, 0, lines=3, color=WHITE)
print("[line0] ", FirmwareText.stats(buf))
buf=ft.draw("MENU", 0, 1, lines=3, color=GREEN, clear=False)
print("[line1] ", FirmwareText.stats(buf))
buf=ft.draw("ISO 400  F5.6", 0, 2, lines=3, color=ORANGE, clear=False)
s=FirmwareText.stats(buf)
print("[line2] ", s)
print("颜色（hex→次数）：", {hex(k):v for k,v in list(s["colors"].items())[:4]})
ft.save_png(os.path.join(HERE,"frame_fwtext.png"), buf, lines=3)
print("已写 _analysis/frame_fwtext.png  调用次数=", ft.calls, " ins=", cpu.ins)
