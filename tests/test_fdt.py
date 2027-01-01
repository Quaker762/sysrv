#
# Test cases for the Kernel's FDT driver
#
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2027 Jesse Buhagiar
#

import pytest
from .qemu import QemuTarget
from pathlib import Path

TEST_ELF = Path(__file__).resolve().parents[1] / "build/tests/test_fdt.elf"

MIB = 1024 * 1024
GIB = 1024 * 1024 * 1024

pytestmark = pytest.mark.parametrize(
    "target",
    [TEST_ELF],
    indirect=True,
)


def ram_size_to_integer(ram_size: str, ram_factor: str) -> int:
    match ram_factor:
        case 'M':
            return int(ram_size) * MIB
        case 'G':
            return int(ram_size) * GIB
        case _:
            assert False, f"unknown ram factor{ram_factor}!"


def test_fdt_get_memory_size(target: QemuTarget):
    # Run until we get to srv_TestLoop
    target.run_until("srv_TestLoop")

    # Get the RAM size straight from the target
    qemu_ram_size = target.memory[:-1]
    qemu_ram_factor = target.memory[-1:]
    expected_ram_size = ram_size_to_integer(qemu_ram_size, qemu_ram_factor)

    # Call srv_fdt_GetMemorySize
    fdt_ram_size = target.call("srv_fdt_GetMemorySize", None)
    assert fdt_ram_size == expected_ram_size


def test_fdt_get_fdt_size(target: QemuTarget):
    # Run until we get to srv_TestLoop
    target.run_until("srv_TestLoop")

    # Call srv_fdt_GetMemorySize
    fdt_size = target.call("srv_fdt_GetFDTSize", None)
    assert fdt_size != 0
