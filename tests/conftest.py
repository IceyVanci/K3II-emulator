"""共享 fixture。

原则：测试里出现的每个数字都必须能指回一条实测记录，否则它只是「今天的输出」。
"""

import hashlib
import pathlib

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
PKG = ROOT / "_research" / "k3ii_fw" / "fwdc230b.bin"
IMAGE = ROOT / "_analysis" / "p0_image.bin"

# 解码后的镜像指纹（P0 验收值）
IMAGE_SHA256 = "1b87bf35b290e4b4e8910beb4055c34f97504b65e249ad65e5ccc0402bd14cfc"


@pytest.fixture(scope="session")
def package() -> bytes:
    if not PKG.exists():
        pytest.skip("原始固件包不存在: %s" % PKG)
    return PKG.read_bytes()


@pytest.fixture(scope="session")
def image() -> bytes:
    if not IMAGE.exists():
        pytest.skip("解码镜像不存在: %s" % IMAGE)
    data = IMAGE.read_bytes()
    assert hashlib.sha256(data).hexdigest() == IMAGE_SHA256, "解码镜像指纹变了"
    return data
