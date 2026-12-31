from pathlib import Path

import pytest

from .qemu import QemuTarget


KERNEL_ELF = Path(__file__).resolve().parents[1] / "build" / "rv64" / "kern64.elf"


@pytest.mark.timeout(10)
@pytest.mark.parametrize("target", [KERNEL_ELF], indirect=True)
def test_qemu_starts_and_stops(target: QemuTarget) -> None:
    process = target._process
    assert process is not None

    try:
        assert target.elf == KERNEL_ELF
        assert process.poll() is None
    finally:
        target.close()
        process.wait(timeout=5)

    assert process.poll() is not None
