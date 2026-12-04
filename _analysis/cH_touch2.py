
import sys, json
sys.path.insert(0,".")
from k3ii.engine.cpu import Cpu
img=open("_analysis/p0_image.bin","rb").read()
c=Cpu(img,mode="strict",with_devices=True); c.timer_enable=True
c.router.log_limit = 10**9
print("log_limit =", c.router.log_limit)
c.run(max_ins=20_000_000)
r=c.router
info=[(d["driver"], int(d["base"],0), int(d["size"],0)) for d in
      json.load(open("k3ii/board/k3ii.json",encoding="utf-8"))["devices"]]
rd=[0]*len(info); wr=[0]*len(info)
for a,n in r.reads.items():
    for i,(nm,b,s) in enumerate(info):
        if b<=a<b+s: rd[i]+=n; break
for rec in r.log:
    a=rec[1]
    for i,(nm,b,s) in enumerate(info):
        if b<=a<b+s: wr[i]+=1; break
rows=sorted([(info[i][0],info[i][1],info[i][2],rd[i],wr[i]) for i in range(len(info))],
            key=lambda x:-(x[3]+x[4]))
print("%-16s %10s %9s %8s %8s" % ("driver","base","size","reads","writes"))
unt=[]
for n,b,s,nr,nw in rows:
    if nr+nw==0: unt.append("%s(0x%08X)"%(n,b)); f="  <== NEVER"
    else: f=""
    print("%-16s  %08X %9X %8d %8d%s" % (n,b,s,nr,nw,f))
print()
print("touched %d / %d ; log=%d total_writes=%d" % (len(info)-len(unt), len(info), len(r.log), r.writes))
print("never:", ", ".join(unt) if unt else "(none)")
