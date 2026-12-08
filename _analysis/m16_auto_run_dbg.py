
import os, sys, time
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
os.chdir(ROOT); sys.path.insert(0, ROOT)
from k3ii.ui.session import EmulatorSession
s=EmulatorSession().start()
try:
    print("boot:", s.boot("checkpoint")["ins"])
    for i in range(4):
        t=time.time(); st=s.run(200_000)
        print("run#%d 用 %.2fs -> ins=%s ticks=%s stop=%r" % (i+1, time.time()-t, st["ins"], st["ticks"], st.get("stop")))
except Exception as e:
    print("异常：", repr(e))
finally:
    s.close()
