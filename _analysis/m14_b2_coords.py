
import os, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
for p in (ROOT,HERE):
    if p not in sys.path: sys.path.insert(0,p)
import profiles
from k3ii.host.fwtext import FirmwareText
cpu,_=profiles.build("P-resume")
ft=FirmwareText(cpu, stride=320)
for (line, col) in ((0,0),(1,0),(2,0),(0,1),(0,2),(0,13)):
    buf=ft.draw("A", col, line, lines=4, clear=True)
    px=[i for i in range(0,len(buf),4) if buf[i:i+4]!=b"\x00"*4]
    if not px:
        print("line=%d col=%d -> 无像素" % (line,col)); continue
    rows=sorted({ (i//4)//320 for i in px }); cols=sorted({ (i//4)%320 for i in px })
    print("line=%d col=%d -> 行 %d..%d（%d 行）列 %d..%d 像素 %d"
          % (line,col,rows[0],rows[-1],len(rows),cols[0],cols[-1],len(px)))
