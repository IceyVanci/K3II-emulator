
import sys, json, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
d=json.load(open("_analysis/lv_supply_profile.json",encoding="utf-8"))
sat=d["sat"]
print("自动供位的寄存器总数:",d["sat_count"])
pg=collections.Counter()
for k in sat:
    a=int(k,16); pg[a>>12]+=1
print("")
print("按 4 KiB 页汇总（页 -> 寄存器数）：")
for p_,n in pg.most_common(20):
    print("   0x%05X000  %d"%(p_,n))
print("")
print("=== 板级设备地址（找成像相关）===")
b=json.load(open("k3ii/board/k3ii.json",encoding="utf-8"))
for dev in b["devices"]:
    nm=dev.get("name","")
    if any(x in nm.lower() for x in ("img","hdmi","sensor","cmos","cap","video","ipu")):
        print("   %-14s %s / %s  driver=%s"%(nm,dev["base"],dev["size"],dev.get("driver")))
