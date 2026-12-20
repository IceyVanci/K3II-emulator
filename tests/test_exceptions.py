"""异常进入的单元测试。

这些断言全部是对着镜像字节本身的，不需要跑仿真，所以既快又不可能漂。
"""

from k3ii.bus.journal import Journal
from k3ii.engine.exceptions import ExceptionUnit


class _FakeUc:
    """只实现 resolve_vector 用到的那一个接口。"""

    def __init__(self, image: bytes, base: int):
        self.image = image
        self.base = base

    def mem_read(self, addr, size):
        off = addr - self.base
        if 0 <= off and off + size <= len(self.image):
            return self.image[off:off + size]
        raise ValueError("unmapped")


def _unit(image):
    return ExceptionUnit(_FakeUc(image, 0x02000000), journal=Journal(),
                         image=image, image_base=0x02000000)


def test_vectors_resolve_to_known_handlers(image):
    u = _unit(image)
    expected = {
        0x04: 0x022EC154,   # undefined
        0x08: 0x022EC204,   # svc
        0x0C: 0x022EC27C,   # prefetch abort
        0x10: 0x022EC28C,   # data abort
        0x18: 0x02000044,   # irq（B 指令形式）
        0x1C: 0x022EC2C0,   # fiq
    }
    for off, target in expected.items():
        got, how = u.resolve_vector(off)
        assert got == target, "向量 0x%02X: 期望 0x%08X，得到 0x%08X" % (off, target, got)
    assert u.resolve_vector(0x18)[1] == "b"
    assert u.resolve_vector(0x08)[1] == "ldr-pc"


def test_reset_vector_is_the_firmware_entry(image):
    assert ExceptionUnit(_FakeUc(image, 0x02000000), image=image,
                         image_base=0x02000000).resolve_vector(0x00)[0] == 0x02000200


def test_unknown_vector_form_is_reported_not_guessed(image):
    u = _unit(image)
    # 伪造一个既不是 ldr-pc 也不是 b 的字：必须明确说 unknown，不能返回 0 冒充答案
    target, how = u.resolve_vector(0x14)          # reserved 向量 = NOP
    assert target == 0
    assert how.startswith("unknown")
