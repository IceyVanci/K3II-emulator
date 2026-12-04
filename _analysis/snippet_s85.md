
---

# §85 自我纠错：unicorn 是支持 VFP 的，我把「惰性 VFP 陷入」误判成了「模拟器没有 FPU」

## 85.1 错误是怎么产生的

查唤醒链时，上下文切换函数 0x0213D20C 里全是 VFP 指令
（vld1.32 / vst1.32 / vldmia {s0..s3}）。我写了个小实验，在**没有打开 FPU** 的
Unicorn 实例上逐条执行 VFP 指令：

@@F@@
vadd.f32 s0,s0,s0      -> Invalid instruction
vldr s0,[r0]           -> Invalid instruction
vstmia r0,{s0,s1}      -> Invalid instruction
vld1.32 {d0},[r0]      -> Invalid instruction
vmov s0,s0             -> Invalid instruction
@@F@@

于是得出结论「本环境的 unicorn 不支持任何 VFP 指令」，并据此给引擎加了
「VFP 一律跳过 + 计次」的钩子，理由是「反正固件不做浮点运算」。

## 85.2 为什么它错了

正确的判断：这五条失败**不是不支持，是 ARM 的惰性 VFP 语义** ——
FPEXC.EN=0 时 VFP 指令必须陷入。而那五条实验里我没有设 FPEXC。

把 FPEXC 设成 0x40000000 再测：

@@F@@
--- FPEXC = 0x00000000 ---   五条全部 Invalid instruction
--- FPEXC = 0x40000000 ---   五条全部执行成功
@@F@@

**而且启动检查点里 FPEXC 本来就是 0x40000000**（实测），
也就是说固件从一开始就把 FPU 打开了，VFP 一直可用。

## 85.3 处理

* 把加进去的 VOC 跳过钩子**完整撤回**（连同比次字段与两个方法）；
* 撤回时也被测试挡了一次：tests/test_armv7_semantics.py 里早就有
  test_vfp_traps_when_fpexc_disabled，它钉住「FPEXC.EN=0 时 VFP 必须陷入」——
  这条既有测试正是这次纠错的把关者；
* 新增一条反向测试 test_vfp_executes_once_firmware_enables_the_fpu，
  断言「FPEXC.EN=1 时 VFP 指令能正常执行」，并把这次的错误过程写进 docstring，
  防止下一个人重复犯。

撤回后：全仓 **149 项**测试全绿，verify_all 退出码 0（严格基线未变）。

## 85.4 顺带澄清的一个事实

任务切换那条链**不是**被 VFP 挡住的：唤醒实验里 0x0213D20C（切换函数）
一次都没被调用过（命中 0），所以根本没走到 VFP。
「86 个任务叫不醒」的原因仍在 §84.7 指出的那一层：
内核的就绪入队在这个分支上是空函数，还没找到真正扫就绪集合的地方。

## 85.5 这次的教训

1. **「不支持」和「按规范陷入」在日志里长得一模一样**，必须用第二个变量（这里是 FPEXC）
   把两者区分开，否则会把正确的硬件语义当成模拟器缺陷。
2. 加钩子之前先看**既有测试在钉什么**。这次是既有测试把我拦住的，
   说明这套回归确实在起作用。
3. 结论写进文档时要带上「怎么测的」，这样下一个人才能发现前提里的洞。
