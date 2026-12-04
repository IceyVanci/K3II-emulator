
"""LV 参考驱动的回归守卫。

为什么需要：_analysis/lv_full2.py 是「LV 能跑多深」的唯一参考实现，
但它自己没有任何断言——引擎或设备模型一改，它的输出就可能悄悄退化，
而没人会发现（本项目已经因为「假虚表漏一张」白跑过一整轮分析）。

这里把 2026-12-01 的实测值钉住，任何变化都必须解释。

用法：py _analysis/verify_lv.py
"""
import sys, re, subprocess, pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]

# 2026-12-01 实测（checkpoint 恢复 + 4000 万条）
EXPECT = {
    "stop": "max-instructions",
    "imaging_regs": 636,
    "display_writes": 0,
    "layer_writes": 0,
    "fb_writes": 19996,
    "fb_sha16": "eeee82e0ddb2d01e",
}

def main() -> int:
    script = ROOT / "_analysis" / "lv_full2.py"
    if not script.exists():
        print("缺少 %s" % script); return 2
    proc = subprocess.run([sys.executable, str(script), "40000000"],
                          capture_output=True, text=True, encoding="utf-8",
                          errors="replace", cwd=str(ROOT))
    out = proc.stdout
    ok = True
    # 2026-12-04：外部审计指出原先不看子进程 return code（崩溃后只要 stdout 有数就会假绿）。
    if proc.returncode != 0:
        print("  [FAIL] %-16s 期望=0 实测=%d（子进程退出码）"
              % ("子进程 returncode", proc.returncode))
        print("        stderr 尾部：%s" % (proc.stderr or "")[-400:])
        ok = False
    def chk(name, want, got):
        nonlocal ok
        good = (want == got)
        ok = ok and good
        print("  [%s] %-16s 期望=%r 实测=%r" % ("OK " if good else "FAIL", name, want, got))
    m = re.search(r"stop=(\S+)", out);            chk("stop", EXPECT["stop"], m.group(1) if m else None)
    m = re.search(r"成像寄存器被读：(\d+)", out);   chk("成像寄存器", EXPECT["imaging_regs"], int(m.group(1)) if m else None)
    m = re.search(r"显示控制器写：(\d+)", out);     chk("显示控制器写", EXPECT["display_writes"], int(m.group(1)) if m else None)
    m = re.search(r"层表写：(\d+)", out);          chk("层表写", EXPECT["layer_writes"], int(m.group(1)) if m else None)
    m = re.search(r"帧缓冲写：(\d+)", out);        chk("帧缓冲写", EXPECT["fb_writes"], int(m.group(1)) if m else None)
    m = re.search(r"主帧缓冲 SHA256\[:16\]=(\w+)", out); chk("帧缓冲 SHA", EXPECT["fb_sha16"], m.group(1) if m else None)
    print("")
    print("LV 参考驱动回归：" + ("全部通过" if ok else "有变化，必须解释"))
    if not ok:
        print("---- 原始输出 ----")
        print(out[-1500:])
    return 0 if ok else 1

if __name__ == "__main__":
    raise SystemExit(main())
