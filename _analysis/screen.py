
"""screen.py —— 把当前帧缓冲渲染成 PNG（模拟器的"屏幕"能力）。

当前状态：
  * 帧缓冲 0x20A00000，512x368，32 位像素（BGRX 布局）
  * 内容是开机时由固件 memcpy 拷进去的开机图案
  * 显示控制器模型在 k3ii/devices/dpu.py
  * 图层尚未登记（层描述表 0x404A7900 全 0），所以控制器是空扫描

用法：
  py _analysis/screen.py                 渲染检查点里的帧缓冲
  py _analysis/screen.py --run 30000000  先跑一段再渲染
"""
import sys, struct, zlib, hashlib
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import UC_ARM_REG_PC
from k3ii.engine import snapshot as S

FB=0x20A00000; W=512; H=368; BPP=4

def png(path,w,h,rows):
    def chunk(t,d):
        return struct.pack(">I",len(d))+t+d+struct.pack(">I",zlib.crc32(t+d)&0xFFFFFFFF)
    ihdr=struct.pack(">IIBBBBB",w,h,8,2,0,0,0)
    dat=b"".join(b"\x00"+r for r in rows)
    open(path,"wb").write(b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",ihdr)
                          +chunk(b"IDAT",zlib.compress(dat,9))+chunk(b"IEND",b""))

def render(uc, path):
    raw=bytes(uc.mem_read(FB, W*H*BPP))
    rows=[]; colors=set()
    for y in range(H):
        line=bytearray(); base=y*W*BPP
        for x in range(W):
            b0,b1,b2,_b3=raw[base+x*BPP:base+x*BPP+BPP]
            colors.add((b0,b1,b2))
            line+=bytes((b0,b1,b2))
        rows.append(bytes(line))
    png(path,W,H,rows)
    sha=hashlib.sha256(raw).hexdigest()[:16]
    print("已写 %s  (%dx%d)  帧缓冲 SHA256[:16]=%s  不同颜色数=%d"%(path,W,H,sha,len(colors)))
    return sha

def main():
    run=0
    for i,a in enumerate(sys.argv):
        if a=="--run" and i+1<len(sys.argv): run=int(sys.argv[i+1])
    IMG=open("_analysis/p0_image.bin","rb").read()
    c,_=S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
    uc=c.mu
    if run:
        c.timer_enable=True; c._stop_reason=""
        st=c.run(max_ins=c.ins+run)
        print("跑了 %d 条，stop=%s"%(run,st["stop_reason"]))
    render(uc, "_analysis/screen.png")

if __name__=="__main__":
    main()
