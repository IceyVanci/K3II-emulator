# -*- coding: utf-8 -*-
"""E-4：用固件自己的 dispatch(0x0213F138) 直接恢复某个任务的上下文，看它跑起来碰什么。

dispatch(tcb):
  unlink(tcb+0x00)              ; 摘出等待链
  state = 4
  tail-call [tcb+0x40]+8        ; 上下文恢复/恢复执行
"""
import sys, os, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_MEM_WRITE, UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_PC, UC_ARM_REG_SP, UC_ARM_REG_R0
from k3ii.engine import snapshot as S

IMG = os.path.join(here, "p0_image.bin"); SNAP = os.path.join(root, "_checkpoints", "boot.k3s")
TB, ST, NSLOT = 0x409F8008, 0xF0, 96
DISPATCH = 0x0213F138
data = open(IMG, "rb").read(); snap = S.read(SNAP)

def z(a):
    if 0x20800000 <= a < 0x20830000: return "DPU"
    if 0x20000000 <= a < 0x20040000: return "DISP"
    if 0x20A00000 <= a < 0x20D00000: return "FB"
    if 0x30000000 <= a < 0x40000000: return "IO300"
    if 0xD0000000 <= a < 0xE0000000: return "IO_D000"
    if 0xF8000000 <= a < 0xFC000000: return "IO_F8"
    if 0xFFF00000 <= a < 0xFFFF0000: return "IO_FFF"
    if 0x40000000 <= a < 0x48000000: return "DDR"
    if 0x3F000000 <= a < 0x41000000: return "SRAM"
    if 0x02000000 <= a < 0x03000000: return "IMG"
    return "other"

def r8(mu, a): return int.from_bytes(bytes(mu.mem_read(a, 1)), "little")
def r32(mu, a): return int.from_bytes(bytes(mu.mem_read(a, 4)), "little")

for slot in (65, 66, 67, 24, 2):
    cpu, _ = S.restore(data, snap, mode="strict", with_devices=True)
    mu = cpu.mu
    t = TB + slot*ST
    if r8(mu, t+0x3B) != 2:
        print("槽%d 不是等待态，跳过" % slot); continue
    obj = r32(mu, t+0x40)
    vs = r32(mu, obj+8) if obj else 0
    writes = collections.Counter(); addrs = collections.Counter(); hist = collections.Counter()
    def on_w(u, access, address, size, value, user, w=writes, ad=addrs):
        w[z(address)] += 1; ad[address] += 1
    def on_c(u, address, size, user, hh=hist):
        hh[address] += 1
    hw = mu.hook_add(UC_HOOK_MEM_WRITE, on_w)
    hc = mu.hook_add(UC_HOOK_CODE, on_c)
    cpu.timer_enable = True
    mu.reg_write(UC_ARM_REG_R0, t)
    sp0, pc0 = mu.reg_read(UC_ARM_REG_SP), mu.reg_read(UC_ARM_REG_PC)
    ins0 = cpu.ins
    cpu._stop_reason = ""
    try:
        cpu.run(entry=DISPATCH, max_ins=cpu.ins + 400_000)
    except Exception as e:
        cpu._stop_reason = "异常:" + str(e)[:40]
    mu.hook_del(hw); mu.hook_del(hc)
    st = r8(mu, t+0x3B)
    print("槽%2d [tcb+0x40]=0x%08X [+8]=0x%08X" % (slot, obj, vs))
    print("     前进=%d 停止=%s 终态=0x%02X 新SP=0x%08X 新PC=0x%08X 老SP=0x%08X"
          % (cpu.ins-ins0, cpu._stop_reason, st, mu.reg_read(UC_ARM_REG_SP), mu.reg_read(UC_ARM_REG_PC), sp0))
    print("     外设写 %s" % dict(writes.most_common(6)))
    print("     热点 PC %s" % ["0x%08X:%d" % kv for kv in hist.most_common(6)])
    print("     热点写地址 %s" % ["0x%08X:%d" % kv for kv in addrs.most_common(5)])
    print()
