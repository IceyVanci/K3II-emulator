
import os, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
os.chdir(ROOT); sys.path.insert(0, ROOT)
from k3ii.ui.body import hit_parts
import profiles
from k3ii.ui.body import compose_parts
parts=compose_parts((0,0,640,210), theme="dark")
rel=[p for p in parts if p["id"]=="front.release"][0]
rx,ry,rw,rh=rel["rect"]
print("front.release rect=%s 中心=(%.1f,%.1f)" % (rel["rect"], rx+rw/2, ry+rh/2))
print("命中=%r" % (hit_parts(parts, rx+rw/2, ry+rh/2),))
# 列出该点附近所有可命中图元
print("同点可命中的图元（原始顺序）：")
for p in parts:
    if p.get("hittable"):
        from k3ii.ui.body import part_contains
        if part_contains(p, rx+rw/2, ry+rh/2):
            print("   ", p["id"])
