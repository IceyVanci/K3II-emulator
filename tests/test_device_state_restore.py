
"""设备状态恢复的回归：快照不能把「后来新增的设备属性」删掉。

背景（本轮实测）：snapshot.apply 原来是 dev.__dict__.clear() 再灌快照里的键。
快照是「保存那一刻」的属性集合；之后给 Usio 加了 _rx_pending / _rx_byte / rx_reads
（H-USIO-RX-LOOP 回环模型），恢复后这些属性被 clear 删掉，等到固件真的写 USIO 时
就 AttributeError: 'Usio' object has no attribute '_rx_pending'。
在「注入 IRQ 0xB0 后跑 100 万条」那次实验里第一次暴露。
"""

import pathlib

import pytest

from k3ii.engine import snapshot as S

ROOT = pathlib.Path(__file__).resolve().parents[1]
SNAP = ROOT / "_checkpoints" / "boot.k3s"
IMAGE = ROOT / "_analysis" / "p0_image.bin"


@pytest.fixture()
def cpu():
    if not SNAP.exists() or not IMAGE.exists():
        pytest.skip("缺少启动检查点或解码镜像")
    c, _ = S.restore(IMAGE.read_bytes(), S.read(str(SNAP)),
                     mode="strict", with_devices=True)
    return c


def _usio(cpu):
    for d in cpu.router.devices:
        if d.name == "usio":
            return d
    raise AssertionError("板级表里没有 usio")


def test_restore_keeps_attributes_added_after_the_snapshot(cpu):
    dev = _usio(cpu)
    for name in ("_rx_pending", "_rx_byte", "rx_reads"):
        assert hasattr(dev, name), "恢复后丢了设备新属性 %s" % name


def test_usio_write_after_restore_does_not_raise(cpu):
    dev = _usio(cpu)
    before = dev.tx_count
    for ch in (0x41, 0x42):
        dev.write(0x54, ch, 2)          # 发一个字节（固件就是这么写的）
    assert dev.tx_count == before + 2


def test_usio_loopback_after_restore(cpu):
    dev = _usio(cpu)
    dev.write(0x14, 0x5A, 2)            # 回环：写进去
    assert dev._rx_pending is True
    dev.on_read(0x14)                    # 读一次就清
    assert dev._rx_pending is False


def test_restore_still_reproduces_saved_device_state(cpu):
    """修完之后仍然要能如实恢复快照里的值（不能变成「只加不覆盖」）。"""
    dev = _usio(cpu)
    assert dev.tx_count >= 0
    snap = S.read(str(SNAP))
    saved = dict(snap.devices)["usio"]
    assert "tx_count" in saved
    assert dev.tx_count == saved["tx_count"]
