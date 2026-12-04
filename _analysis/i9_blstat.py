
import sys, collections
sys.path.insert(0,".")
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
def word(a):
    o=a-BASE
    if o<0 or o+4>len(IMG): return None
    return int.from_bytes(IMG[o:o+4],"little")
tot=0; stat=collections.Counter(); off_by_4=[]
for i in range(len(IMG)//4):
    w=int.from_bytes(IMG[i*4:i*4+4],"little")
    if (w & 0x0F000000)!=0x0B000000:   # B/BL with cond
        continue
    if ((w>>24)&0xF)==0xA:  # plain B, skip
        continue
    a=BASE+i*4
    d=w & 0xFFFFFF
    if d & 0x800000: d-=0x1000000
    tgt=(a+8+d*4)&0xFFFFFFFF
    w2=word(tgt)
    if w2 is None: continue
    tot+=1
    kind=None
    if w2==0xE12FFF1E: kind="bx lr（返回桩）"
    elif (w2>>16)==0xE92D: kind="push{...,lr} 函数入口"
    elif (w2>>24)==0xEA: kind="b 跳转"
    else: kind="其它"
    stat[kind]+=1
    if kind=="bx lr（返回桩）" and len(off_by_4)<10:
        w3=word(tgt+4)
        off_by_4.append((hex(a),hex(tgt),hex(w2),hex(w3) if w3 is not None else "-",
                         "下一字像函数入口" if w3 is not None and (w3>>16)==0xE92D else ""))
print("带条件的 BL 总数:", tot)
for k,v in stat.most_common():
    print("  目标处是 %-22s %d (%.1f%%)" % (k,v,100.0*v/tot))
print()
print("目标落在 bx lr 上的样本（检查 +4 是否才是真入口）:")
for r in off_by_4: print("   call@%s -> %s  该处=%s  下一字=%s %s" % r)
