{
  "name": "k3ii",
  "note": "地址映射是数据不是代码。每一项都必须能指回一条实测记录（见 evidence 字段）。",
  "image_base": "0x02000000",
  "reset_entry": "0x02000200",
  "ram": [
    {
      "name": "dram",
      "base": "0x40000000",
      "size": "0x80000000",
      "evidence": "#108448 写 0x80020000；#712074 写 0x7EA1FFFC；#712867 写 0xBFC1C7FC；0xC0000000 起为 SRAM，故 DRAM 到 0xC0000000 为止（2 GiB）。H-DRAM-SIZE"
    }
  ],
  "sram": [
    {
      "name": "sram",
      "base": "0xC0000000",
      "size": "0x00010000",
      "evidence": "复位路径 0x02000200 先写 0xC0001FFC"
    }
  ],
  "boot_mirror": {
    "name": "boot-mirror",
    "base": "0x00000000",
    "size": "0x00001000",
    "evidence": "向量表在镜像 0x02000000 处用 LDR-PC 指向 0x02000200/0x022ECxxx，只有被镜像到 0 才可能生效。H-VEC-ALIAS"
  },
  "devices": [
    {
      "driver": "clk",
      "base": "0xF8100000",
      "size": "0x2000",
      "status": "MODELED",
      "unknowns": [
        "定时器只按 LOAD+1 建模，预分频与级联未建模",
        "0x10C 是单个中断号（不是位图，已实测），多个已启用源同时挂起时的返回规则未验证"
      ],
      "nextValidation": "同时挂起两个已启用源，确认 0x10C 返回哪一个、应答顺序如何",
      "evidence": "T3-clkblock.md",
      "producerPcs": [
        "0x02121F18",
        "0x02121F24",
        "0x02121F3C",
        "0x02121F48",
        "0x02121F64",
        "0x02121F80",
        "0x02121F9C",
        "0x02121FB8"
      ],
      "consumerPcs": [
        "0x02000050",
        "0x021222F4",
        "0x021222F8",
        "0x02122778",
        "0x021229A4",
        "0x02122BB8",
        "0x022E6944",
        "0x022E695C"
      ],
      "producerPcCount": 53,
      "consumerPcCount": 12
    },
    {
      "driver": "clk-handshake",
      "base": "0xF8102000",
      "size": "0x1000",
      "status": "PARTIAL",
      "unknowns": [
        "0x730/0x77C/0x7BC/0x7FC 的『写 1 后自清零』是假设 H-CLK-730，未经真机确认"
      ],
      "nextValidation": "找到写这些寄存器的驱动，确认写完是否真的轮询读回",
      "evidence": "T3-clkblock.md + H-CLK-730",
      "producerPcs": [
        "0x02128468",
        "0x021284B4",
        "0x021284E8",
        "0x021284F4",
        "0x02128544",
        "0x02128560",
        "0x022E6824",
        "0x022E682C"
      ],
      "consumerPcs": [
        "0x02128478",
        "0x02128550",
        "0x02128568",
        "0x0272C7D4",
        "0x0272C82C",
        "0x0272C840"
      ],
      "producerPcCount": 10,
      "consumerPcCount": 6
    },
    {
      "driver": "ddr",
      "base": "0x20050000",
      "size": "0x10000",
      "status": "PARTIAL",
      "unknowns": [
        "12 个状态寄存器恒返回 1 是模型值，不是实测时序",
        "初始化完成与时钟稳定之间的关系未建模"
      ],
      "nextValidation": "统计初始化期间对这些寄存器的读次数分布，确认是否存在先 0 后 1 的窗口",
      "evidence": "R3-ddr.md",
      "producerPcs": [
        "0x022E719C",
        "0x022E71A8",
        "0x022E71B4",
        "0x022E71E4",
        "0x022E71F0",
        "0x022E71FC",
        "0x022E7208",
        "0x022E7214"
      ],
      "consumerPcs": [
        "0x022E7240",
        "0x022E73F4",
        "0x022E7554",
        "0x022E7568",
        "0x022E75D4",
        "0x022E75E8",
        "0x022E7654",
        "0x022E7668"
      ],
      "producerPcCount": 45,
      "consumerPcCount": 8
    },
    {
      "driver": "ddr-phy",
      "base": "0x20060000",
      "size": "0x10000",
      "status": "PARTIAL",
      "unknowns": [
        "同 ddr：12 个状态寄存器恒返回 1 是模型值",
        "PHY 与控制器之间的握手顺序未建模"
      ],
      "nextValidation": "统计初始化期间对这些寄存器的读次数分布",
      "evidence": "R3-ddr.md",
      "producerPcs": [
        "0x022E71C0",
        "0x022E71CC",
        "0x022E71D8",
        "0x022E7264",
        "0x022E7270",
        "0x022E727C",
        "0x022E7288",
        "0x022E7294"
      ],
      "consumerPcs": [
        "0x022E72C0",
        "0x022E7528",
        "0x022E7594",
        "0x022E75A8",
        "0x022E7614",
        "0x022E7628",
        "0x022E7694",
        "0x022E76A8"
      ],
      "producerPcCount": 45,
      "consumerPcCount": 8
    },
    {
      "driver": "shadow",
      "name": "pinmux",
      "base": "0xD0001000",
      "size": "0x1000",
      "status": "SHADOW_ONLY",
      "unknowns": [
        "14 个偏移全部没有位语义",
        "是引脚复用表还是别的配置块未确认"
      ],
      "nextValidation": "列出写 0xD0001xxx 的全部 PC，检查写入值是否呈位图形态",
      "evidence": "首触 #3572 区域",
      "producerPcs": [
        "0x022E6864",
        "0x022E6870",
        "0x022E687C",
        "0x022E6888",
        "0x022E6894",
        "0x022E68A0",
        "0x022E68AC",
        "0x022E68B8"
      ],
      "consumerPcs": [
        "0x022E68D8",
        "0x022E68EC",
        "0x022E6900",
        "0x022E6928",
        "0x022E6C44",
        "0x022E6C58",
        "0x022E70A0",
        "0x02306524"
      ],
      "producerPcCount": 40,
      "consumerPcCount": 30
    },
    {
      "driver": "shadow",
      "name": "gpio",
      "base": "0xD0002000",
      "size": "0x1000",
      "status": "SHADOW_ONLY",
      "unknowns": [
        "7,055 次读全部能与后继写配对，未观察到『读后不写回』的采样点",
        "输入位来自哪一位未确认"
      ],
      "nextValidation": "全表统计『只读不写』的偏移；若存在，即可作为按键输入候选",
      "evidence": "首触 #3572 区域",
      "producerPcs": [
        "0x022E6970",
        "0x022E697C",
        "0x022E6988",
        "0x022E6994",
        "0x022E69A0",
        "0x022E69AC",
        "0x022E69B8",
        "0x022E69C4"
      ],
      "consumerPcs": [
        "0x02703B88",
        "0x02703BB4",
        "0x02703BD4",
        "0x02703BF0",
        "0x02703C50",
        "0x02703C7C",
        "0x02703D18",
        "0x02703D44"
      ],
      "producerPcCount": 150,
      "consumerPcCount": 12
    },
    {
      "driver": "shadow",
      "name": "sysctl",
      "base": "0xD0000000",
      "size": "0x1000",
      "status": "SHADOW_ONLY",
      "unknowns": [
        "8 处引用点的功能未分类"
      ],
      "nextValidation": "列出引用点 PC 并逐个分类（配置 / 状态 / 复位）",
      "evidence": "首触 #3572 区域",
      "producerPcs": [
        "0x0251F968",
        "0x0251F974",
        "0x0251F980",
        "0x0251F98C",
        "0x0254CF0C",
        "0x0254CF18",
        "0x0254CF24"
      ],
      "consumerPcs": [
        "0x0251F960",
        "0x0251F96C",
        "0x0251F978",
        "0x0251F984",
        "0x0254CF04",
        "0x0254CF10",
        "0x0254CF1C"
      ],
      "producerPcCount": 7,
      "consumerPcCount": 7
    },
    {
      "driver": "shadow",
      "name": "padcfg",
      "base": "0xFFF64000",
      "size": "0x1000",
      "status": "SHADOW_ONLY",
      "unknowns": [
        "只写不读，写入值集合未分析",
        "在整个 20M 条指令里只出现写、没有读，说明它不是状态轮询对象"
      ],
      "nextValidation": "统计写入值集合与出现顺序",
      "evidence": "只写",
      "producerPcs": [
        "0x022E6918"
      ],
      "consumerPcs": [],
      "producerPcCount": 1,
      "consumerPcCount": 0
    },
    {
      "driver": "shadow",
      "name": "sys0",
      "base": "0xF8000000",
      "size": "0x1000",
      "status": "SHADOW_ONLY",
      "unknowns": [
        "全镜像 362 处字面量引用，功能未分类",
        "在整个 20M 条指令里只出现写、没有读，说明它不是状态轮询对象"
      ],
      "nextValidation": "抽样归类引用点，判断是否为系统控制寄存器族",
      "evidence": "首触 #3572",
      "producerPcs": [
        "0x022E7130"
      ],
      "consumerPcs": [],
      "producerPcCount": 1,
      "consumerPcCount": 0
    },
    {
      "driver": "shadow",
      "name": "sys1",
      "base": "0xCF000000",
      "size": "0x1000",
      "status": "SHADOW_ONLY",
      "unknowns": [
        "首触 #3575，语义未明",
        "在整个 20M 条指令里只出现写、没有读，说明它不是状态轮询对象"
      ],
      "nextValidation": "确认它与 sys0 是否同一族",
      "evidence": "首触 #3575",
      "producerPcs": [
        "0x022E713C"
      ],
      "consumerPcs": [],
      "producerPcCount": 1,
      "consumerPcCount": 0
    },
    {
      "driver": "shadow",
      "name": "ddrreg",
      "base": "0x20040000",
      "size": "0x1000",
      "status": "PARTIAL",
      "unknowns": [
        "+0x24 bit0 = DDR 就绪是假设 H-DDR-24，依据是 373,770 次无超时自旋",
        "kick 例程 0x024B8534 在整个 boot 从未被调用，原因未知",
        "『+0x24 bit0 恒为 1』是本模型给的，真机是否如此未验证；可用 profile ready-not-forced 对照"
      ],
      "nextValidation": "确认 +0x24 bit0 的真实语义，并解释 kick 例程为何不被调用",
      "force": {
        "0x24": "0x1"
      },
      "evidence": "首触 #3578（pc=0 的早期阶段写 +0x04/+0x80/+0xA0..AC/+0xC0）| 完成位（17:0x 取证）：0x0258E368 是**无超时**自旋——bl 0x024B8550 读 +0x24 再 and #1，为 0 就跳回自己；irq=29 下 5M~8M 区间同一条指令执行 373,770 次，串口再无输出。同一族还有一个 kick 写 +0x20 bit0 的例程（0x024B8534 orrne/biceq #1），**但整个 boot 从未调用它**（0x20040020 零写入，只有 +0x04/+0x08/+0x0C/+0x80/+0xA0..AC 各一次）。因此该控制器在进入这个轮询时就必须是「就绪」状态，+0x24 的 bit0 只能由硬件保证为 1。H-DDR-24",
      "profiles": {
        "ready-forced": {},
        "ready-not-forced": {
          "force": {}
        }
      },
      "profile": "ready-forced",
      "producerPcs": [
        "0x022E7148",
        "0x022E7154",
        "0x022E7160",
        "0x022E716C",
        "0x022E7178",
        "0x022E7184",
        "0x022E7190",
        "0x024B8388"
      ],
      "consumerPcs": [
        "0x024B8394",
        "0x024B83DC",
        "0x024B840C",
        "0x024B843C",
        "0x024B846C",
        "0x024B849C",
        "0x024B84CC",
        "0x024B853C"
      ],
      "producerPcCount": 54,
      "consumerPcCount": 52
    },
    {
      "driver": "codecbus",
      "name": "codecbus",
      "base": "0x30013000",
      "size": "0x1000",
      "status": "PARTIAL",
      "unknowns": [
        "H-CODEC-04：写 bit7 启动、状态 bit7 完成；但完成实际靠中断，本模型不投该中断",
        "总线对象 0x40B2F998 的 +0x18 曾为 0，根因未查明"
      ],
      "nextValidation": "找出 0x40B2F998 由谁构造，确认 +0x18 何时被赋值",
      "evidence": "首触 #15863562：pc=0x02754E44 在此处写 4 字节 | 身份（17:5x 取证）：音频编解码器总线控制器——0x02754E3C 按对象 +0x18/+0x1C/+0x20.. 依次写本块寄存器；0x027550C4/D4/E4/F4 是状态位 getter；上电后 AudioC 的 SetReg/GetReg 全部失败并刷屏。H-CODEC-04",
      "producerPcs": [
        "0x02754DE8",
        "0x02754E00",
        "0x02754E44",
        "0x02754E4C",
        "0x02754E58",
        "0x02754E60",
        "0x02754E6C",
        "0x02754E74"
      ],
      "consumerPcs": [
        "0x02754DDC",
        "0x02754DF4",
        "0x02754F00",
        "0x02754F14",
        "0x02754F44",
        "0x02754F90",
        "0x02754FDC",
        "0x02754FEC"
      ],
      "producerPcCount": 16,
      "consumerPcCount": 13
    },
    {
      "driver": "shadow",
      "name": "blkfff45",
      "base": "0xFFF40000",
      "size": "0x20000",
      "status": "SHADOW_ONLY",
      "unknowns": [
        "首触在 11.25 亿条指令处，晚于启动完成，前置条件未知",
        "20M 处仍未被访问（该块首触在第 11.25 亿条指令处）"
      ],
      "nextValidation": "定位该写之前必须先成立的条件",
      "evidence": "首触 #1125202647：pc=0x024E4A00 在 0xFFF50300 写 4 字节值 1，严格模式 strict-reject。按 0xFFF4/0xFFF5 两段一并登记（同属 0xFFF6 外设区下方的连续块）",
      "producerPcs": [],
      "consumerPcs": [],
      "producerPcCount": 0,
      "consumerPcCount": 0
    },
    {
      "driver": "shadow",
      "name": "blkfff6",
      "base": "0xFFF60000",
      "size": "0x1000",
      "status": "SHADOW_ONLY",
      "unknowns": [
        "全运行只被读 1 次，读取者未定位",
        "20M 处仍未被访问（首触在第 11.24 亿条指令处）"
      ],
      "nextValidation": "找到读取 PC 并确认它等待什么",
      "evidence": "首触 #1124687133：pc=0x0254666C 在此读 4 字节，严格模式 strict-reject。夹在 padcfg 0xFFF64000 与 exiu 0xFFF6F000 之间，同属 0xFFF6 外设区",
      "producerPcs": [],
      "consumerPcs": [],
      "producerPcCount": 0,
      "consumerPcCount": 0
    },
    {
      "driver": "shadow",
      "name": "blk20a8",
      "base": "0x20A00000",
      "size": "0x300000",
      "status": "SHADOW_ONLY",
      "unknowns": [
        "1.14e9 条指令内写 78,850 次、读 0 次——从未被采样",
        "8 个 0x20A8xxxx 通道窗口各 8,192 次写，是配置上传还是输出驱动未确认",
        "『这是按键/GPIO 块』目前只是推断",
        "20M 处仍未被访问；首次写入出现在第 11.24 亿条指令附近"
      ],
      "nextValidation": "找出第一个读 0x20A8xxxx 的 PC；若全程不存在，说明采样方从未运行",
      "evidence": "首触 #1124113265：pc=0x027128BC 在此写 4 字节 0x00FF00FF，严格模式 strict-reject；#1124114033 又在 +0x1000 写同值，说明是一个跨页的填充区域（疑似 DMA/帧缓冲测试图案）。尺寸按 64 KiB 登记，越过文件加载超时重试（65535 tick）之后才出现",
      "producerPcs": [],
      "consumerPcs": [],
      "producerPcCount": 0,
      "consumerPcCount": 0
    },
    {
      "driver": "shadow",
      "name": "blk20d5",
      "base": "0x20D50000",
      "size": "0x1000",
      "status": "SHADOW_ONLY",
      "unknowns": [
        "单字节读一次，用途未明"
      ],
      "nextValidation": "确认它是否属于 DDR 初始化序列的下一站",
      "evidence": "首触 #3901361：pc=0x024BA1B0 在此处做 1 字节读，严格模式 strict-reject。该地址在 0x20040024 就绪位为 1 之后才首次出现，属于 DDR 初始化序列的下一站",
      "producerPcs": [
        "0x024BA1B8",
        "0x024BA1D0",
        "0x024BA1E0",
        "0x024BA1F0",
        "0x024BA200",
        "0x024BA210",
        "0x024BA220",
        "0x024BA230"
      ],
      "consumerPcs": [
        "0x024BA1B0",
        "0x024BA1C8",
        "0x024BA1D8",
        "0x024BA1E8",
        "0x024BA1F8",
        "0x024BA208",
        "0x024BA218",
        "0x024BA228"
      ],
      "producerPcCount": 32,
      "consumerPcCount": 32
    },
    {
      "driver": "shadow",
      "name": "mpcore",
      "base": "0xFFFF0000",
      "size": "0x10000",
      "status": "SHADOW_ONLY",
      "unknowns": [
        "只读 0xFFFFA040 一次，未确认是否为 A9 私有外设区"
      ],
      "nextValidation": "确认 SCU/私有定时器是否在此，以及内核是否使用",
      "evidence": "首触 #91638 读 0xFFFFA040",
      "producerPcs": [
        "0x02008564"
      ],
      "consumerPcs": [
        "0x0200855C",
        "0x02008584"
      ],
      "producerPcCount": 1,
      "consumerPcCount": 2
    },
    {
      "driver": "shadow",
      "name": "dsp-exc",
      "base": "0x30012000",
      "size": "0x1000",
      "status": "SHADOW_ONLY",
      "unknowns": [
        "通道寄存器按 0x10 递增，全部是读-改-写，位语义未明"
      ],
      "nextValidation": "提取通道号与位操作的对应关系",
      "evidence": "首触 #714901，0x0273D02C 的读-改-写通道寄存器 | 归属更正（13:00 取证）：DSP 异常状态块；紧邻 DSP Data Abort before PC 串 (0x0273D188)",
      "producerPcs": [
        "0x0252636C",
        "0x02526388",
        "0x025263B8",
        "0x025263F0",
        "0x0252644C",
        "0x025264B4",
        "0x025264EC"
      ],
      "consumerPcs": [
        "0x0252635C",
        "0x02526378",
        "0x025263A8",
        "0x025263E0",
        "0x0252643C",
        "0x025264A4",
        "0x025264DC",
        "0x02526654"
      ],
      "producerPcCount": 7,
      "consumerPcCount": 8
    },
    {
      "driver": "usio",
      "base": "0x30080000",
      "size": "0x1000",
      "status": "PARTIAL",
      "unknowns": [
        "H-USIO-5D / H-USIO-13：状态 bit2 = 发送就绪且恒 1",
        "9 位数据域格式未确认"
      ],
      "nextValidation": "确认 bit2 的真实来源，并核对输出字符是否与固件意图一致",
      "evidence": "TX 例程 0x02707380，H-USIO-5D",
      "producerPcs": [
        "0x0213C9BC",
        "0x0213CA10",
        "0x0213CA64",
        "0x0213CAB8",
        "0x0213CB0C",
        "0x0213CB60",
        "0x026CA6D4",
        "0x026CA6DC"
      ],
      "consumerPcs": [
        "0x026CA500",
        "0x026CA738",
        "0x026CA768",
        "0x026CA7FC",
        "0x026CA85C",
        "0x026CA980",
        "0x026CAAC8",
        "0x02707308"
      ],
      "producerPcCount": 40,
      "consumerPcCount": 18
    },
    {
      "driver": "shadow",
      "name": "imgproc0",
      "base": "0xC6000000",
      "size": "0x1000",
      "status": "PARTIAL",
      "unknowns": [
        "+0x2C bit24 忙位自清零是假设 H-C600-2C24",
        "帧缓冲地址寄存器未定位",
        "忙位自清零是本模型给的；可用 profile busy-sticky 对照"
      ],
      "nextValidation": "找出写帧缓冲地址的寄存器，这是屏幕目标的直接入口",
      "force": {
        "0x2C": "0x00000002",
        "0x24": "0x00070E00"
      },
      "self_clear": {
        "0x2C": "0x01000000"
      },
      "evidence": "实测 #1,005,504 读 0xC6000204（首触）；#1,0xx,xxx 处 0x0256D9C0 无超时轮询 0xC600002C 的 bit1（ublx #1,#1），恒为 0 则永久死等。H-C600-2C | +0x24 是状态寄存器：0x0256F758..0x0256F7B4 一族 getter 分别取 bit18/17/16/11/10/9，0x0256DD98 无超时轮询 bit17。H-C600-24 | 归属更正（13:00 取证）：多级图像处理单元信息表驱动（0x029DCFD4 的 Dump 串）；**不是显示端口**",
      "profiles": {
        "busy-self-clear": {},
        "busy-sticky": {
          "self_clear": {}
        }
      },
      "profile": "busy-self-clear",
      "producerPcs": [
        "0x0256FB8C",
        "0x0256FCC4",
        "0x0256FD18",
        "0x0256FD5C",
        "0x02570358",
        "0x02570374",
        "0x02570394",
        "0x025703B0"
      ],
      "consumerPcs": [
        "0x0256F76C",
        "0x0256F77C",
        "0x0256FB80",
        "0x0256FBD8",
        "0x0256FD08",
        "0x0256FD4C",
        "0x02570344",
        "0x02570364"
      ],
      "producerPcCount": 15,
      "consumerPcCount": 17
    },
    {
      "driver": "shadow",
      "name": "imgproc1",
      "base": "0xC7000000",
      "size": "0x1000",
      "status": "PARTIAL",
      "unknowns": [
        "同 imgproc0：忙位自清零是假设",
        "与 imgproc0 的分工未明"
      ],
      "nextValidation": "确认两块是并联还是串联",
      "force": {
        "0x2C": "0x00000002",
        "0x24": "0x00070E00"
      },
      "self_clear": {
        "0x2C": "0x01000000"
      },
      "evidence": "实测 #1,013,868 首触读 0xC7000204；#6,000,000 处同一轮询 0x0256D9C0 等到的是 0xC700002C 的 bit1。与 0xC600 同形同语义 | +0x24 是状态寄存器：0x0256F758..0x0256F7B4 一族 getter 分别取 bit18/17/16/11/10/9，0x0256DD98 无超时轮询 bit17。H-C600-24 | 归属更正（13:00 取证）：同上，第二实例 | 完成位（20:1x 取证）：0x0256FC58 先读本块 +0x2C、置 bit24(0x01000000)、写回；紧接着 0x0256DBF8 的循环 bl 0x0256FC98（取 bit24）在 bit24==1 时原地重试——实测 10M 内 211,742 次。故 bit24 是「忙」，硬件完成后自清。H-C600-2C24",
      "producerPcs": [
        "0x0256FB8C",
        "0x0256FCC4",
        "0x0256FD18",
        "0x0256FD5C",
        "0x02570358",
        "0x02570374",
        "0x02570394",
        "0x025703B0"
      ],
      "consumerPcs": [
        "0x0256F76C",
        "0x0256F77C",
        "0x0256FB80",
        "0x0256FBD8",
        "0x0256FD08",
        "0x0256FD4C",
        "0x02570344",
        "0x02570364"
      ],
      "producerPcCount": 15,
      "consumerPcCount": 17
    },
    {
      "driver": "shadow",
      "name": "dsp-exc2",
      "base": "0x30011000",
      "size": "0x1000",
      "status": "SHADOW_ONLY",
      "unknowns": [
        "与 0x30012000 同族，分工未明"
      ],
      "nextValidation": "确认 0x30011000 与 0x30012000 的关系",
      "evidence": "实测 #1,031,049 在 0x02755508 写 0x30011000；与 0x30012000 相邻，疑为同类通道块 | 归属更正（13:00 取证）：0x30011000，与 0x30012000 同族",
      "producerPcs": [
        "0x0271A5D0",
        "0x02755508"
      ],
      "consumerPcs": [
        "0x0271A5C0",
        "0x0271C210"
      ],
      "producerPcCount": 2,
      "consumerPcCount": 2
    },
    {
      "driver": "shadow",
      "name": "blk200x",
      "base": "0x20070000",
      "size": "0x00810000",
      "status": "SHADOW_ONLY",
      "unknowns": [
        "0x20070000 起 8 MiB 窗口，内部结构未解析"
      ],
      "nextValidation": "按 64 KiB 块统计访问分布，找出热点子块",
      "evidence": "实测 #3,181,248 读 0x200A0000、#3,182,288 读 0x200C0000（步长 0x20000），访问器 0x026E4A7C 只取 bit0；判为 0x200x0000 一族的小控制块，整段先做影子 | 实测 #3,183,404 还需覆盖 0x20070000（ddr-phy 与本块之间原本有 64 KiB 空洞）",
      "producerPcs": [
        "0x024B6258",
        "0x024B6A3C",
        "0x024D4E94",
        "0x024D4EA4",
        "0x024D4EC0",
        "0x0252C5D0",
        "0x0252C5DC",
        "0x0252C610"
      ],
      "consumerPcs": [
        "0x0230650C",
        "0x024B1B64",
        "0x024B6248",
        "0x024D4E90",
        "0x024D4EA0",
        "0x024D4EB4",
        "0x0252C5C8",
        "0x0252C5D4"
      ],
      "producerPcCount": 274,
      "consumerPcCount": 281
    },
    {
      "driver": "shadow",
      "name": "blk2003",
      "base": "0x20030000",
      "size": "0x10000",
      "status": "SHADOW_ONLY",
      "unknowns": [
        "低端实设备区，与 0x200x0000 一族关系未明"
      ],
      "nextValidation": "统计访问偏移分布",
      "evidence": "实测 #3,183,328 读 0x20030000（0x024B32E8）；0x200x0000 一族的低端实例，紧邻 ddrreg 0x20040000",
      "producerPcs": [],
      "consumerPcs": [
        "0x024B32E8"
      ],
      "producerPcCount": 0,
      "consumerPcCount": 1
    },
    {
      "driver": "shadow",
      "name": "blk2000",
      "base": "0x20000000",
      "size": "0x00030000",
      "status": "SHADOW_ONLY",
      "unknowns": [
        "基座控制区，写入语义未明"
      ],
      "nextValidation": "统计访问偏移分布",
      "evidence": "实测 #3,183,549 读 0x20000000（0x024E836C）；0x200x0000 一族的基座，止于 ddrreg 0x20040000",
      "producerPcs": [
        "0x024E8330",
        "0x024E8344",
        "0x024E83BC",
        "0x024E8414",
        "0x024E8464",
        "0x024E8488",
        "0x024E84AC",
        "0x024E84C0"
      ],
      "consumerPcs": [
        "0x024E8328",
        "0x024E833C",
        "0x024E836C",
        "0x024E83B4",
        "0x024E83C8",
        "0x024E8408",
        "0x024E845C",
        "0x024E8480"
      ],
      "producerPcCount": 34,
      "consumerPcCount": 36
    },
    {
      "driver": "shadow",
      "name": "sric",
      "base": "0x30070000",
      "size": "0x1000",
      "status": "SHADOW_ONLY",
      "unknowns": [
        "与 USIO 相邻，功能未明"
      ],
      "nextValidation": "确认是否为串行接口控制器",
      "evidence": "实测 #3,189,532 在 0x02820CD8 读 0x30070000；与 USIO 0x30080000 相邻，属 0x3xxxxxxx 外设段 | 归属更正（13:00 取证）：[Scheduler] SRIC Handshake NG!! (0x02824904)",
      "producerPcs": [
        "0x02820A08",
        "0x02820A24",
        "0x02820A34",
        "0x02820AC4",
        "0x02820AD8",
        "0x02820AE4",
        "0x02820B14",
        "0x02820B24"
      ],
      "consumerPcs": [
        "0x028209FC",
        "0x02820A18",
        "0x02820A28",
        "0x02820AB8",
        "0x02820AD0",
        "0x02820ADC",
        "0x02820B08",
        "0x02820B18"
      ],
      "producerPcCount": 27,
      "consumerPcCount": 27
    },
    {
      "driver": "shadow",
      "name": "hdmi",
      "base": "0x30018000",
      "size": "0x1000",
      "status": "SHADOW_ONLY",
      "unknowns": [
        "55 个引用点，用途未明",
        "20M 处仍未被访问（与 hdmi 相关的最早引用在更晚的阶段）"
      ],
      "nextValidation": "抽样归类引用点，判断是否为显示输出通路",
      "evidence": "同页字符串 trace IO_HDMI@0x025464A3；0x30018000 在字面量池里有 55 个访问点、字节宽访问（storage-surface 取证）。启动路径未访问，先做影子",
      "producerPcs": [],
      "consumerPcs": [],
      "producerPcCount": 0,
      "consumerPcCount": 0
    },
    {
      "driver": "shadow",
      "name": "blk30014",
      "base": "0x30014000",
      "size": "0x1000",
      "status": "SHADOW_ONLY",
      "unknowns": [
        "与 0x3001xxxx 一族关系未明"
      ],
      "nextValidation": "确认与 dsp-exc / dsp-exc2 的关系",
      "evidence": "实测 #3,190,146 在 0x02718CA4 读 0x3001406C；0x3001xxxx 一族，与 0x30011000/0x30012000 相邻",
      "producerPcs": [
        "0x02718CB4"
      ],
      "consumerPcs": [
        "0x02718CA4",
        "0x0271B71C"
      ],
      "producerPcCount": 1,
      "consumerPcCount": 2
    },
    {
      "driver": "shadow",
      "name": "exiu",
      "base": "0xFFF6F000",
      "size": "0x1000",
      "status": "SHADOW_ONLY",
      "unknowns": [
        "外部中断单元，但当前未与任何中断源建立连接"
      ],
      "nextValidation": "确认它是否对应 58 个已启用源中的某几个",
      "evidence": "实测 #3,190,192 在 0x0256BA48 读 0xFFF6F000；早期 R4 取证已把它标为外部中断单元 EXIU（只读 +0x008）",
      "producerPcs": [
        "0x0256B7D0",
        "0x0256B80C",
        "0x0256B9EC",
        "0x0256BB4C"
      ],
      "consumerPcs": [
        "0x0256B7C0",
        "0x0256B7FC",
        "0x0256B9DC",
        "0x0256BA48",
        "0x0256BB3C"
      ],
      "producerPcCount": 4,
      "consumerPcCount": 5
    },
    {
      "driver": "shadow",
      "name": "blkc3000",
      "base": "0xC3000000",
      "size": "0x10000",
      "status": "SHADOW_ONLY",
      "unknowns": [
        "IRQ 104/105/106/107 的处理函数（pc=0x0261BE20）分别读 +0x004/+0x80C/+0x1110/+0x1210",
        "块内按 0x800/0x1000/0x1200 分段，疑似每通道一组寄存器，语义未明"
      ],
      "nextValidation": "把本块接上后重跑 IRQ 104..107，看处理函数是否走完并把事件投递给 EMTsk",
      "producerPcs": [],
      "consumerPcs": [],
      "producerPcCount": 0,
      "consumerPcCount": 0,
      "evidence": "注入 irq104/105/106/107 后分别在 0x0261BE20 读到 0xC3000004/0xC300080C/0xC3001110/0xC3001210，严格模式 strict-unknown-access"
    },
    {
      "driver": "shadow",
      "name": "blk3002",
      "base": "0x30020000",
      "size": "0x1000",
      "status": "SHADOW_ONLY",
      "unknowns": [
        "IRQ 143/144/148 的处理函数（pc=0x029784B8）分别读 +0x014/+0x024/+0x064",
        "与 0x3001xxxx 一族相邻，是否同一外设的不同窗口未确认"
      ],
      "nextValidation": "接上本块后重跑 IRQ 143/144/148，确认处理函数是否走完",
      "producerPcs": [],
      "consumerPcs": [],
      "producerPcCount": 0,
      "consumerPcCount": 0,
      "evidence": "注入 irq143/144/148 后 0x029784B8 读 0x30020014/0x30020024/0x30020064，严格模式 strict-unknown-access"
    },
    {
      "driver": "shadow",
      "name": "blkd0010",
      "base": "0xD0010000",
      "size": "0x1000",
      "status": "SHADOW_ONLY",
      "unknowns": [
        "IRQ 194 的处理函数（pc=0x024FC658）读 +0x034",
        "与 0xD0000/0xD0001/0xD0002 相邻，是否同属引脚/GPIO 组未确认"
      ],
      "nextValidation": "接上本块后重跑 IRQ 194，确认处理函数是否走完",
      "producerPcs": [],
      "consumerPcs": [],
      "producerPcCount": 0,
      "consumerPcCount": 0,
      "evidence": "注入 irq194 后 0x024FC658 读 0xD0010034，严格模式 strict-unknown-access"
    }
  ]
}
