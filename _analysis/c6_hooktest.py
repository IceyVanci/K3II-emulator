
# -*- coding: utf-8 -*-
"""找出让 Unicorn 跳过未实现指令的正确办法，以及 ARM CPU 模型常量在哪。"""
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import unicorn

print("== CPU 模型常量位置 ==")
for modname in ("unicorn", "unicorn.unicorn", "unicorn.unicorn_py3.unicorn"):
    try:
        mod = __import__(modname, fromlist=["x"])
    except Exception as e:
        print("  %-28s 导入失败 %r" % (modname, e)); continue
    names = [n for n in dir(mod) if "CPU_ARM" in n]
    print("  %-28s CPU_ARM 常量 %d 个: %s" % (modname, len(names), names[:6]))

print()
print("== 线程局部：可用的 hook 类型 ==")
hooks = [n for n in dir(unicorn) if n.startswith("UC_HOOK_") and "INSN" in n]
print("  " + ", ".join(hooks))

print()
print("== 测试一：INSN_INVALID 回调返回 True 是否能让执行继续 ==")
IMG = open("_analysis/p0_image.bin", "rb").read()
uc = unicorn.Uc(unicorn.UC_ARCH_ARM, unicorn.UC_MODE_ARM)
uc.mem_map(0x02000000, 0x01000000)
uc.mem_write(0x02000000, IMG[:0x1000000])
# 0x0202025C = EE190F11 (mrc p15,c9,c1,0)，后面跟一条 mov r0,#0x200 / bx lr
seen = {"n": 0}
def on_invalid(uc_, user):
    pc = uc_.reg_read(unicorn.arm_const.UC_ARM_REG_PC)
    seen["n"] += 1
    seen["pc"] = pc
    uc_.reg_write(unicorn.arm_const.UC_ARM_REG_PC, pc + 4)
    return True
try:
    uc.hook_add(unicorn.UC_HOOK_INSN_INVALID, on_invalid)
except Exception as e:
    print("  挂 hook 失败: %r" % e)
uc.reg_write(unicorn.arm_const.UC_ARM_REG_SP, 0xC0008000)
uc.reg_write(unicorn.arm_const.UC_ARM_REG_CPSR, 0x13 | 0x40)
try:
    uc.emu_start(0x0202025C, 0, count=50)
    why = "ok"
except unicorn.UcError as e:
    why = "UcError: %s" % e
print("  结果: %s;  hook 调用 %d 次; 最后的 pc=0x%08X" % (why, seen["n"], seen.get("pc", 0)))
