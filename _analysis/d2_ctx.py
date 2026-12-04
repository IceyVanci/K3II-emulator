
import sys, time
sys.path.insert(0,".")
from k3ii.engine.cpu import Cpu
img=open("_analysis/p0_image.bin","rb").read()
c=Cpu(img,mode="strict",with_devices=True)
ctx=c.mu.context_save()
print("context_save type:", type(ctx))
for attr in ("context","size","raw"):
    print("  has", attr, "=", hasattr(ctx, attr))
try:
    b=bytes(ctx.context) if hasattr(ctx,"context") else None
    print("context bytes len:", len(b) if b is not None else "n/a")
except Exception as e:
    print("bytes(ctx.context) failed:", e)
try:
    import pickle
    p=pickle.dumps(ctx)
    print("pickle ok len", len(p))
except Exception as e:
    print("pickle failed:", e)
print("dir:", [a for a in dir(ctx) if not a.startswith("_")])
