
"""re_lv1.py — 影子读回 vs 一次性 0xFF 供位 的对照实验（只读分析用，不改 k3ii/ 与镜像）

模式：
  shadow  : 成像区块按「影子寄存器」语义：读回上次写入值，未写过=0（seed 可调）
  ones    : 复刻 lv_full.py 的一次性 0xFF 供位（对照组）
"""
import sys, collections, hashlib
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import (UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3,
                               UC_ARM_REG_LR,UC_ARM_REG_PC,UC_ARM_REG_SP,UC_ARM_REG_CPSR)
from k3ii.engine import snapshot as S

LVS=0x41800000; FAKE_VT=0x41900000; FAKE_STUB=0x41920000
STUB=0x0F000FF0; STK=0x0F0007F0; LVS_OBJ=0x40A02B28

def run(n=20_000_000, mode="shadow", seeds=None, quiet=False):
    IMG=open("_analysis/p0_image.bin","rb").read()
    c,_=S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
    uc=c.mu
    def u32(a):
        try: return int.from_bytes(bytes(uc.mem_read(a,4)),"little")
        except Exception: return None
    def u8(a):
        try: return int.from_bytes(bytes(uc.mem_read(a,1)),"little")
        except Exception: return None
    def w32(a,v): uc.mem_write(a,(v&0xFFFFFFFF).to_bytes(4,"little"))
    for base,size in ((0x0F000000,0x1000),(0x41900000,0x1000),(0x41920000,0x1000)):
        try: uc.mem_read(base,4)
        except Exception: uc.mem_map(base,size)
    uc.mem_write(STUB,b"\xFE\xFF\xFF\xEA")
    uc.mem_write(LVS,b"\x00"*0x10000)
    uc.mem_write(FAKE_VT,b"\x00"*0x1000); uc.mem_write(FAKE_STUB,b"\x00"*0x1000)
    w32(FAKE_STUB,0xE3A00000); w32(FAKE_STUB+4,0xE12FFF1E)
    pc0=uc.reg_read(UC_ARM_REG_PC); cpsr0=uc.reg_read(UC_ARM_REG_CPSR)
    def call(entry,args=(),limit=2_000_000):
        done={"ok":False}
        def p0(u,a,s,user):
            if a==STUB: done["ok"]=True; unicorn.Uc.emu_stop(u)
        h=uc.hook_add(unicorn.UC_HOOK_CODE,p0)
        c._pending_irq=None; c._irq_due=False; c._due_irq=None; c._wfi_resume=None
        c.timer_enable=False; c.irq_period=0
        uc.reg_write(UC_ARM_REG_CPSR,cpsr0|0x80); uc.reg_write(UC_ARM_REG_LR,STUB); uc.reg_write(UC_ARM_REG_SP,STK)
        for i,a in enumerate(args): uc.reg_write([UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3][i],a)
        c.max_ins=c.ins+limit; c._stop_reason=""
        c.run(entry=entry,max_ins=c.max_ins)
        uc.hook_del(h)
        uc.reg_write(UC_ARM_REG_SP,0x409F7FF8); uc.reg_write(UC_ARM_REG_CPSR,cpsr0)
        return done["ok"]
    TB=0x409F8008+68*0xF0
    call(0x02662C04,[LVS],500_000)
    for off in range(0,0x1000,4): w32(FAKE_VT+off,FAKE_STUB)
    w32(LVS,FAKE_VT)
    sp=u32(TB+0xE0); w32(sp,LVS+0x14); w32(sp+0x54,0x026743B0)
    call(0x0213F068,[TB,0],300_000)

    seed=dict(seeds or {})
    RD=collections.Counter()        # addr -> read count
    RDPC=collections.Counter()      # (addr,pc) -> count
    WR=collections.Counter()        # addr -> write count
    FIRST=set()
    FB=collections.Counter(); D=collections.Counter()
    def onr(u,access,address,size,value,user):
        if 0x20000000<=address<0x30000000:
            RD[address]+=1
            try: pc=u.reg_read(UC_ARM_REG_PC)
            except Exception: pc=0
            if address not in FIRST:
                FIRST.add(address)
                RDPC[(address,pc)]+=1
            if mode=="ones":
                try: u.mem_write(address,b"\xff"*max(size,4))
                except Exception: pass
                return
            # shadow: 读回值由板级 shadow 设备维护；仅对 seed 表覆盖
            if address in seed:
                try: u.mem_write(address,(seed[address]&0xFFFFFFFF).to_bytes(4,"little"))
                except Exception: pass
    def onw(u,access,address,size,value,user):
        if 0x20000000<address<0x30000000: WR[address]+=1
        if 0x20800000<=address<0x20830000: D[(address,value)]+=1
        if 0x20A00000<=address<0x20D00000: FB[address>>12]+=1
    uc.hook_add(unicorn.UC_HOOK_MEM_READ,onr)
    uc.hook_add(unicorn.UC_HOOK_MEM_WRITE,onw)
    K={0x02673390:"LV_init",0x026743B0:"lv_main",0x02672CE0:"ctor",0x024E4D88:"+4[4:7]",
       0x026C4894:"cfg_frame",0x026C47A0:"cfg_a",0x026C30A0:"cfg_b",0x026C2C98:"cfg_c",
       0x026C4E74:"b40",0x026C5A3C:"b48",0x026C391C:"wait_idle"}
    H=collections.Counter()
    def p(u,a,s,user):
        if a in K: H[K[a]]+=1
    hh=uc.hook_add(unicorn.UC_HOOK_CODE,p)
    c.timer_enable=True; c._stop_reason=""
    try: c.run(entry=pc0,max_ins=c.ins+8_000_000)
    except Exception: pass
    h=u32(LVS_OBJ)
    if h and h!=LVS_OBJ: call(0x0213F0C8,[h,0x00],300_000)
    c.timer_enable=True; c._stop_reason=""
    try: st=c.run(entry=pc0,max_ins=c.ins+n); stop=st["stop_reason"]; pcend=st.get("pc")
    except Exception as e: stop="uc-error:"+type(e).__name__; pcend=None
    uc.hook_del(hh)
    fb=hashlib.sha256(bytes(uc.mem_read(0x20A00000,512*368*4))).hexdigest()[:16]
    print("### mode=%s insns=%d"%(mode,n))
    try: pcend=hex(pcend) if isinstance(pcend,int) else str(pcend)
    except Exception: pcend="?"
    print("stop=%s  pc=%s  关键点=%s"%(stop, pcend, dict(H)))
    print("成像区块: 读过寄存器=%d  写过的寄存器=%d  显示写=%d 帧缓冲写=%d"%(len(RD),len(WR),sum(D.values()),sum(FB.values())))
    print("槽68状态=%s  主帧缓冲SHA=%s"%(u8(TB+0x3B),fb))
    top=[(a,n2) for a,n2 in RD.most_common(25)]
    print("读次数 TOP25:")
    for a,n2 in top:
        firstpc=[pc for (ad,pc) in RDPC if ad==a]
        print("   %08X x%-8d first@PC=%s"%(a,n2,";".join("%08X"%p for p in firstpc[:3])))
    print("写次数 TOP15:", ["%08X x%d"%(a,n2) for a,n2 in WR.most_common(15)])
    where=[(a,pc) for (a,pc) in RDPC]
    print("首读PC分布(前20):", ["%08X@%08X"%(a,pc) for a,pc in where[:20]])
    return {"stop":stop,"nreg":len(RD),"nwr":len(WR),"fb":sum(FB.values()),"H":dict(H),"RD":RD,"WR":WR,"RDPC":RDPC,"pc":pcend}

if __name__=="__main__":
    n=20_000_000; mode="shadow"
    for a in sys.argv[1:]:
        if a.isdigit(): n=int(a)
        elif a in ("shadow","ones"): mode=a
    run(n,mode)
