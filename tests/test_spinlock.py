#
# Test cases for the Kernel's Spinlock code
#
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2027 Jesse Buhagiar
#

import pytest
from .qemu import QemuTarget
from pathlib import Path

TEST_ELF = Path(__file__).resolve().parents[1] / "build/tests/test_spinlock.elf"

pytestmark = pytest.mark.parametrize(
    "target",
    [TEST_ELF],
    indirect=True,
)


def test_spinlock_init_anon(target: QemuTarget):
    # Run until we get to srv_TestLoop
    target.run_until("srv_TestLoop")

    assert target.call("spinlock_InitAnonymous", "&test_lock") is None
    lock_val = target.read8_at_address("&test_lock.lock")
    name_ptr = target.read64_at_symbol("test_lock.name")
    cpu_owner = target.read8_at_symbol("test_lock.cpu")

    assert lock_val == 0, "spinlock lockval not 0 on init!"
    assert name_ptr == 0

    # FIXME: We need some way of reading signed integers too
    assert cpu_owner == 255


def test_spinlock_acquire(target: QemuTarget):
    # Run until we get to srv_TestLoop
    target.run_until("srv_TestLoop")

    assert target.call("spinlock_Acquire", "&test_lock") is None

    lock_val = target.read8_at_address("&test_lock.lock")
    cpu_owner = target.read8_at_symbol("test_lock.cpu")

    assert lock_val == 1, "spinlock lockval not 1 on acquire!"
    assert cpu_owner == 0


def test_spinlock_release(target: QemuTarget):
    # Run until we get to srv_TestLoop
    target.run_until("srv_TestLoop")

    assert target.call("spinlock_Release", "&test_lock") is None

    lock_val = target.read8_at_address("&test_lock.lock")
    cpu_owner = target.read8_at_symbol("test_lock.cpu")

    assert lock_val == 0, "spinlock lockval not 0 on release!"

    # FIXME: We need some way of reading signed integers too
    assert cpu_owner == 255
