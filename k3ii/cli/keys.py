
"""keys：按一下模拟按键，看固件自己怎么反应。

为什么需要这个命令
    按键这一块现在能跑通了，但证据散在十几个 _analysis 脚本里：
    A9 侧要跑 60 万条才看得出「S2 按下会走发事件分支」；
    C-Core 侧要先跑约 41 万条把服务构造出来，再调它自己的折叠函数与串行读。
    这个命令把两条链固定下来，一条命令给出可读的对照表。

两条链（都不是补丁，都是固件自己的代码在跑）
    A9 侧：任务 0x02560838 读资源对象 0x40B202A8（0xD0002054 掩码 0x02 = S2，低电平=按下），
           按下时走 0x02560858 的「发事件」分支。
    C-Core 侧：CSwitchService::0x0209C720(obj, 0) 全量折叠，
           把 0xD000200C.bit4(S1) / 0xD0002054.bit0(AF) / bit1(S2) 折进状态 byte5；
           CMatrixSwitchService::0x0209BFE8(obj, g) 经 USIO 通道 1 串行读出三组位图。

用法
    py -m k3ii.cli.keys             # 两条链都跑
    py -m k3ii.cli.keys --fast      # 只跑 C-Core 那两条
"""

import argparse
import pathlib
import sys

from ..engine import snapshot as S
from ..engine.secondcore import SecondCore

_ROOT = pathlib.Path(__file__).resolve().parents[2]
_IMAGE = _ROOT / "_analysis" / "p0_image.bin"
_SNAP = _ROOT / "_checkpoints" / "boot.k3s"

# ---- A9 侧（实测地址）----
S2_REG, S2_MASK = 0xD0002054, 0x02
A9_BRANCH = 0x02560858        # bleq 0x0270C3CC —— 只有「按下」才走到

# ---- C-Core 侧（实测地址）----
S1_REG, S1_MASK = 0xD000200C, 0x10
AF_MASK = 0x01                 # 与 S2 同寄存器
SWITCH_INIT = 0x0209C210       # CSwitchService::init（在它入口抓 this）
MATRIX_CTOR = 0x0209BDE4       # CMatrixSwitchService 构造器
COLLAPSE = 0x0209C720          # 全量折叠
MATRIX_SAMPLE = 0x0209BFE8     # 单组采样
STATE_AF, STATE_S2, STATE_S1 = 0, 1, 4

# 演示用的三组位图（任意取值，只为证明读回的是「当前组」而不是固定值）
MATRIX_BITS = (0x15, 0x22, 0x90)

# 具名按键 -> (GPIO 数据寄存器, 掩码)。
# 出处：C-Core 自己的硬件资源登记表 0x40006944（实测 264 项，见 k3ii/host/keypad.py 的
# KEY_RESOURCES）。这里只列「一个键一位」的直读键，24 位矩阵不在此列。
CORE_KEYS = {
    "AF": (S2_REG, AF_MASK),
    "S2": (S2_REG, S2_MASK),
    "S1": (S1_REG, S1_MASK),
}


def parse_key_args(items):
    """把命令行里的 NAME=0|1 解析成 [(name, level)]。

    注意语义：这里给的是**原始电平**，不是「按下/松开」。固件里两处读助手的极性相反
    （0x02703BD0 是位为 0 算按下，0x02703BF0 是位为 1 算成功），所以不在命令行层替用户
    决定极性；命令行只改电平，由固件自己判定，结果直接打印出来。
    """
    out = []
    for it in items or []:
        if "=" not in it:
            raise SystemExit("--key 需要 NAME=0|1 形式，收到 %r" % (it,))
        name, _, val = it.partition("=")
        name = name.strip()
        if name not in CORE_KEYS:
            raise SystemExit("未知按键 %r；可用 %s" % (name, sorted(CORE_KEYS)))
        if val.strip() not in ("0", "1"):
            raise SystemExit("电平只能是 0 或 1，收到 %r" % (val,))
        out.append((name, int(val.strip())))
    return out


def _load():
    if not _IMAGE.exists() or not _SNAP.exists():
        raise SystemExit("缺少解码镜像或启动检查点：%s / %s" % (_IMAGE, _SNAP))
    return S.restore(_IMAGE.read_bytes(), S.read(str(_SNAP)),
                     mode="strict", with_devices=True)[0]


def _setbit(uc, addr, mask, on):
    v = int.from_bytes(bytes(uc.mem_read(addr, 4)), "little")
    v = (v | mask) if on else (v & ~mask & 0xFFFFFFFF)
    uc.mem_write(addr, v.to_bytes(4, "little"))


def a9_side(budget=600_000):
    """S2 在 A9 侧：唯一变量是 0xD0002054 的 bit1。"""
    from unicorn import UC_HOOK_CODE
    from unicorn.arm_const import UC_ARM_REG_PC
    out = {}
    for label, pressed in (("未按", False), ("按下", True)):
        cpu = _load()
        uc = cpu.mu
        _setbit(uc, S2_REG, S2_MASK, not pressed)   # 低电平=按下
        hits = [0]

        def hook(u, address, size, user):
            if address == A9_BRANCH:
                hits[0] += 1

        h = uc.hook_add(UC_HOOK_CODE, hook)
        cpu._stop_reason = ""
        before = cpu.ins
        cpu.run(entry=uc.reg_read(UC_ARM_REG_PC), max_ins=before + budget)
        uc.hook_del(h)
        out[label] = hits[0]
    return out


def ccore_side(groups=MATRIX_BITS, extra=()):
    """S1 / AF / S2 / 矩阵 24 位在 C-Core 侧：都调固件自己的函数。"""
    core = SecondCore(_load())
    core.reset()
    core.watch_call(SWITCH_INIT)
    core.watch_call(MATRIX_CTOR)
    core.attach_switch_matrix(list(groups))
    for _ in range(160):
        if core.captured(SWITCH_INIT) and core.captured(MATRIX_CTOR):
            break
        if core.run(5_000)["reason"] != "count":
            break
    sw = core.captured(SWITCH_INIT)
    mtx = core.captured(MATRIX_CTOR)
    if not sw:
        return None
    st = core.u32(sw + 0x80)
    rows = []
    for label, (af, s2, s1) in (("全不按", (0, 0, 0)), ("只按 AF", (1, 0, 0)),
                                ("只按 S2", (0, 1, 0)), ("只按 S1", (0, 0, 1)),
                                ("三个都按", (1, 1, 1))):
        _setbit(core.uc, S2_REG, AF_MASK, af)
        _setbit(core.uc, S2_REG, S2_MASK, s2)
        _setbit(core.uc, S1_REG, S1_MASK, s1)
        core.call(COLLAPSE, [sw, 0], limit=400_000)
        b5 = core.u8(st + 5)
        rows.append((label, b5, (b5 >> STATE_AF) & 1, (b5 >> STATE_S2) & 1,
                     (b5 >> STATE_S1) & 1))
    # 命令行 --key 指定的电平（在预设场景之后再跑，且三个键都显式赋值，避免残留）
    for label, levels in extra:
        for nm, (addr, mask) in CORE_KEYS.items():
            _setbit(core.uc, addr, mask, levels.get(nm, 0))
        core.call(COLLAPSE, [sw, 0], limit=400_000)
        b5 = core.u8(st + 5)
        rows.append((label, b5, (b5 >> STATE_AF) & 1, (b5 >> STATE_S2) & 1,
                     (b5 >> STATE_S1) & 1))
    return {"core": core, "sw": sw, "rows": rows, "mtx": mtx, "state": st}


def main(argv=None):
    ap = argparse.ArgumentParser(description="按一下模拟按键，看固件怎么反应")
    ap.add_argument("--fast", action="store_true", help="跳过 A9 侧那条 60 万条的链")
    ap.add_argument("--key", action="append", default=[], metavar="NAME=0|1",
                    help="给具名按键设一个**原始电平**，可重复；NAME 取 %s"
                         % "/".join(sorted(CORE_KEYS)))
    args = ap.parse_args(argv)
    cli_keys = parse_key_args(args.key)

    if not args.fast:
        print("=== A9 侧：S2 全按（0xD0002054 bit1，低电平=按下）===")
        print("    看的是固件 0x02560858「发事件」分支被执行了几次")
        r = a9_side()
        for k, v in r.items():
            print("      %-4s -> %d 次" % (k, v))
        ok = r["按下"] > r["未按"]
        print("    结论：%s" % ("按下时确实多走了发事件分支" if ok else "没有差异（需要排查）"))
        print()

    print("=== C-Core 侧：0x0209C720(obj, 0) 全量折叠 ===")
    extra = []
    if cli_keys:
        lv = {"AF": 0, "S2": 0, "S1": 0}
        lv.update(dict(cli_keys))
        extra.append(("命令行 " + " ".join("%s=%d" % kv for kv in cli_keys), lv))
    res = ccore_side(extra=extra)
    if not res:
        print("    没能在 80 万条内构造出 CSwitchService，跳过")
        return 1
    print("    CSwitchService 对象 = 0x%08X（固件自己 malloc 的）" % res["sw"])
    print("    %-10s %-10s %-6s %-6s %-6s" % ("场景", "status[5]", "AF", "S2", "S1"))
    for label, b5, af, s2, s1 in res["rows"]:
        print("    %-10s 0x%02X       %-6d %-6d %-6d"
              % (label, b5 if b5 is not None else 0, af, s2, s1))
    print()
    print("    说明：AF=0xA0(byte5.bit0) S2=0xA1(bit1) S1=0x42(bit4)；")
    print("          位为 1 表示该键处于按下状态，全部由固件自己的判定算出。")
    print()

    print("=== 24 位矩阵（经 USIO 通道 1 串行读回，三组各 8 位）===")
    if not res["mtx"]:
        print("    没构造出 CMatrixSwitchService，跳过")
        return 0
    core, obj = res["core"], res["mtx"]
    total = 0
    for g in range(3):
        core.set_matrix_group(g, MATRIX_BITS[g])
        core.call(MATRIX_SAMPLE, [obj, g], limit=300_000)
        byte = core.u8(obj + g + 0x09) or 0
        total |= (byte & 0xFF) << (8 * g)
        print("    组%d 位图 = 0x%02X  （期望 0x%02X）%s"
              % (g, byte, MATRIX_BITS[g], "" if byte == MATRIX_BITS[g] else "  ← 不符"))
    print("    24 位合计 = 0x%06X" % total)
    print("    说明：组选通由固件写 0xD0002004 的 bit3/4/5 决定（低有效）；")
    print("          位图由模拟器补的串行应答器回答，固件按自己的协议读回。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
