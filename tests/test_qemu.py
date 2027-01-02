#
# Test cases for the QemuTarget class
#
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2027 Jesse Buhagiar
#

from pathlib import Path

import pytest
from elftools.elf.elffile import ELFFile

from .qemu import QemuTarget


KERNEL_ELF = Path(__file__).resolve().parents[1] / "build" / "rv64" / "kern64.elf"


@pytest.mark.timeout(10)
@pytest.mark.parametrize("target", [KERNEL_ELF], indirect=True)
def test_qemu_starts_and_stops(target: QemuTarget) -> None:
    process = target._process
    assert process is not None
    assert target._gdb is not None
    gdb_process = target._gdb.gdb_process
    assert gdb_process is not None

    try:
        assert target.elf == KERNEL_ELF
        assert process.poll() is None
        assert gdb_process.poll() is None
    finally:
        target.close()
        process.wait(timeout=5)

    assert process.poll() is not None
    assert gdb_process.poll() is not None


@pytest.fixture
def memory_sample(target: QemuTarget) -> tuple[int, bytes]:
    # boot_info is in physical RAM and the target is paused before boot.
    with target.elf.open("rb") as elf_file:
        elf = ELFFile(elf_file)
        symbol = elf.get_section_by_name(".symtab").get_symbol_by_name("boot_info")[0]
        address = symbol["st_value"]

    # Each read width must yield a different value, even on future kernel builds.
    data = bytes.fromhex("89abcdef01234567")
    target._gdb_command(f"-data-write-memory-bytes {address:#x} {data.hex()}")
    return address, data


@pytest.mark.timeout(10)
@pytest.mark.parametrize("target", [KERNEL_ELF], indirect=True)
@pytest.mark.parametrize("reader,size", [
    (QemuTarget.read8_at_symbol, 1),
    (QemuTarget.read16_at_symbol, 2),
    (QemuTarget.read32_at_symbol, 4),
    (QemuTarget.read64_at_symbol, 8),
])
def test_qemu_read_at_symbol(target: QemuTarget, memory_sample, reader, size) -> None:
    _, data = memory_sample
    assert reader(target, "boot_info") == int.from_bytes(data[:size], byteorder="little")


@pytest.mark.timeout(10)
@pytest.mark.parametrize("target", [KERNEL_ELF], indirect=True)
@pytest.mark.parametrize("reader,size", [
    (QemuTarget.read8_at_address, 1),
    (QemuTarget.read16_at_address, 2),
    (QemuTarget.read32_at_address, 4),
    (QemuTarget.read64_at_address, 8),
])
def test_qemu_read_at_address(target: QemuTarget, memory_sample, reader, size) -> None:
    address, data = memory_sample
    expected = int.from_bytes(data[:size], byteorder="little")
    assert reader(target, address) == expected
    assert reader(target, hex(address)) == expected


@pytest.mark.timeout(10)
@pytest.mark.parametrize("target", [KERNEL_ELF], indirect=True)
def test_qemu_read_invalid_address(target: QemuTarget) -> None:
    with pytest.raises(RuntimeError, match="Unable to read memory"):
        target.read64_at_address(0)


@pytest.mark.timeout(10)
@pytest.mark.parametrize("target", [KERNEL_ELF], indirect=True)
def test_qemu_read_invalid_symbol(target: QemuTarget) -> None:
    with pytest.raises(RuntimeError, match="No symbol"):
        target.read64_at_symbol("__nonexistent_test_symbol")


@pytest.mark.timeout(10)
@pytest.mark.parametrize("target", [KERNEL_ELF], indirect=True)
def test_qemu_get_all_registers(target: QemuTarget):
    registers = target.get_all_register_names()

    # Print them out (so that we can see if -s is passed to pytest)
    print(registers)

    assert registers is not None

@pytest.mark.timeout(10)
@pytest.mark.parametrize("target", [KERNEL_ELF], indirect=True)
def test_qemu_set_get_register_value(target: QemuTarget):
    target.set_register_value("t1", 0xaabbccdd00112233)
    value = target.get_register_value("t1")

    assert value == 0xaabbccdd00112233
