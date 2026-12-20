"""intmap 的回归：必须读对表，并且如实报告「有没有人注册中断」。

这个测试存在的直接原因：早期版本把 0x40308328 当成派发表基址（错了），
读出一张「irq 0/2/4/6 -> USIO」的映射并写进了文档。那张映射是错的。

正确做法是两级间接：0x02152228 -> RAM 变量 -> 表基址（运行期 0x409F2808），
再通过分支槽 0x022F3524 + n*4 的 B 目标判断是否被改写。
"""

from k3ii.cli import intmap


def test_table_base_is_two_level_indirection(image):
    out = intmap.collect(image, max_ins=4_000_000)
    assert out["base_ptr_value"], "第一级指针没读到"
    assert out["table_base"], "第二级表基址没读到"
    # 早期错误版本会得到 0x40308328；正确值在 DRAM 里
    assert out["table_base"] != "0x40308328", \
        "又读回错误的那张表了（0x40308328 是 .bss，不是派发表）"


def test_default_target_is_stable(image):
    out = intmap.collect(image, max_ins=4_000_000)
    assert out["default_target"] == "0x025CD64C"


def test_no_interrupt_is_installed_at_idle(image):
    """实测：跑到空闲态时一个中断处理函数都没装（所有分支槽仍是默认目标）。

    这不是缺陷，是事实——固件还没走到驱动注册中断那一步。
    哪天真装上了，这条会失败，提醒我们更新结论。
    """
    out = intmap.collect(image, max_ins=4_000_000)
    assert out["installed"] == [], "有中断被注册了，结论需要更新: %s" % out["installed"]
