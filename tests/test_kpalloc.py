#
# Test cases for the Kernel Physical Memory Allocator
#
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2027 Jesse Buhagiar
#

import pytest
from .qemu import QemuTarget
from pathlib import Path
from elftools.elf.elffile import ELFFile

TEST_ELF = Path(__file__).resolve().parents[1] / "build/tests/test_kpalloc.elf"
PAGE_SIZE = 4096

pytestmark = pytest.mark.parametrize(
    "target",
    [TEST_ELF],
    indirect=True,
)


def test_kpalloc_alloc_page(target: QemuTarget):
    # Run until we get to srv_TestLoop
    target.run_until("srv_TestLoop")

    # Make sure we get a valid pointer back
    free_pages = target.read64_at_symbol("free_pages")
    page = target.call("srv_kpalloc_AllocPage")
    memory_base = target.read64_at_symbol("phys_base_address")
    memory_size = target.call("srv_fdt_GetMemorySize")

    assert page
    assert page % PAGE_SIZE == 0
    assert memory_base <= page < memory_base + memory_size
    assert target.read64_at_symbol("free_pages") == free_pages - 1


def test_kpalloc_free_page(target: QemuTarget):
    # Run until we get to srv_TestLoop
    target.run_until("srv_TestLoop")

    # Allocate a page, free it, and then alloc
    free_pages = target.read64_at_symbol("free_pages")
    allocated_page_addr = target.call("srv_kpalloc_AllocPage")
    assert allocated_page_addr
    assert target.read64_at_symbol("free_pages") == free_pages - 1

    # Now free the page
    target.call("srv_kpalloc_FreePage", allocated_page_addr)
    assert target.read64_at_symbol("free_pages") == free_pages

    #
    # Let's allocate again. Given the page is freed correctly, we should
    # get the same value as allocated_page_addr
    #
    assert target.call("srv_kpalloc_AllocPage") == allocated_page_addr
    assert target.read64_at_symbol("free_pages") == free_pages - 1


def test_kpalloc_alloc_contig(target: QemuTarget):
    # Run until we get to srv_TestLoop
    target.run_until("srv_TestLoop")

    # Allocate a page
    first_allocated = target.call("srv_kpalloc_AllocPage")
    second_allocated = target.call("srv_kpalloc_AllocPage")

    assert first_allocated
    assert second_allocated == (first_allocated + PAGE_SIZE)


def _init_small_allocator(target: QemuTarget, memory_size: int) -> int:
    # Use a fresh bitmap and a small range of physical RAM to exercise edge cases
    # without making thousands of inferior calls through GDB.
    target.run_until("srv_TestLoop")
    base = target.call("srv_kpalloc_AllocPage")
    assert base
    target.call("srv_kpalloc_InitPageAllocator", base, memory_size)
    return base


def test_kpalloc_boot_reserved_regions(target: QemuTarget):
    target.run_until("srv_TestLoop")

    with target.elf.open("rb") as elf_file:
        elf = ELFFile(elf_file)
        kernel_start = elf.header["e_entry"]
        kernel_end = elf.get_section_by_name(".symtab").get_symbol_by_name("__kernel_end")[0]["st_value"]

    regions = [
        (kernel_start, kernel_end - kernel_start),
        (target.read64_at_symbol("fdt_info_block"), target.call("srv_fdt_GetFDTSize")),
    ]

    # Read the firmware's reserved-memory ranges from the parsed device tree.
    region_count = target.call("srv_fdt_GetReservedRegionCount")
    region_ptr = target.call("srv_kalloc_EternalAlloc", 16)
    for index in range(region_count):
        target.call("srv_fdt_GetReservedMemoryRegion", index, region_ptr)
        regions.append((target.read64_at_address(region_ptr), target.read64_at_address(region_ptr + 8)))

    memory_base = target.read64_at_symbol("phys_base_address")
    memory_size = target.call("srv_fdt_GetMemorySize")
    bitmap_addr = target.read64_at_symbol("page_bitmap")
    bitmap_size = target.read64_at_symbol("bitmap_entry_count") * 8
    bitmap = target._read_memory(bitmap_addr, bitmap_size)

    for start, length in regions:
        first_page = (start - memory_base) // PAGE_SIZE
        end_page = (start + length - memory_base + PAGE_SIZE - 1) // PAGE_SIZE
        for page in range(first_page, end_page):
            assert bitmap & (1 << page), f"Reserved page {memory_base + page * PAGE_SIZE:#x} is free"

    assert target.read64_at_symbol("free_pages") == memory_size // PAGE_SIZE - bitmap.bit_count()


@pytest.mark.parametrize("memory_size", [0, PAGE_SIZE - 1])
def test_kpalloc_no_full_pages(target: QemuTarget, memory_size: int):
    _init_small_allocator(target, memory_size)

    assert target.call("srv_kpalloc_AllocPage") == 0
    assert target.read64_at_symbol("free_pages") == 0


def test_kpalloc_zero_length_reservation(target: QemuTarget):
    base = _init_small_allocator(target, 64 * PAGE_SIZE)

    target.call("srv_kpalloc_MarkRegionUnusable", base, 0)

    assert target.read64_at_symbol("free_pages") == 64
    assert target.call("srv_kpalloc_AllocPage") == base


def test_kpalloc_reservation_crosses_bitmap_boundary(target: QemuTarget):
    base = _init_small_allocator(target, 128 * PAGE_SIZE)

    # Leave page 62 free and reserve pages 63 and 64 across two bitmap words.
    target.call("srv_kpalloc_MarkRegionUnusable", base, 62 * PAGE_SIZE)
    target.call("srv_kpalloc_MarkRegionUnusable", base + 63 * PAGE_SIZE, 2 * PAGE_SIZE)

    assert target.read64_at_symbol("free_pages") == 64
    assert target.call("srv_kpalloc_AllocPage") == base + 62 * PAGE_SIZE
    assert target.call("srv_kpalloc_AllocPage") == base + 65 * PAGE_SIZE
    assert target.read64_at_symbol("free_pages") == 62


def test_kpalloc_free_crosses_bitmap_boundary(target: QemuTarget):
    base = _init_small_allocator(target, 128 * PAGE_SIZE)
    target.call("srv_kpalloc_MarkRegionUnusable", base, 63 * PAGE_SIZE)

    last_page_in_word = target.call("srv_kpalloc_AllocPage")
    first_page_in_next_word = target.call("srv_kpalloc_AllocPage")
    assert last_page_in_word == base + 63 * PAGE_SIZE
    assert first_page_in_next_word == base + 64 * PAGE_SIZE
    assert target.call("srv_kpalloc_AllocPage") == base + 65 * PAGE_SIZE

    # Free in reverse order, then verify the lowest free page is reused first.
    target.call("srv_kpalloc_FreePage", first_page_in_next_word)
    target.call("srv_kpalloc_FreePage", last_page_in_word)
    assert target.read64_at_symbol("free_pages") == 64
    assert target.call("srv_kpalloc_AllocPage") == last_page_in_word
    assert target.call("srv_kpalloc_AllocPage") == first_page_in_next_word
    assert target.call("srv_kpalloc_AllocPage") == base + 66 * PAGE_SIZE


@pytest.mark.parametrize("trailing_bytes", [0, PAGE_SIZE - 1])
def test_kpalloc_exhaustion(target: QemuTarget, trailing_bytes: int):
    base = _init_small_allocator(target, 128 * PAGE_SIZE + trailing_bytes)
    last_page = base + 127 * PAGE_SIZE

    # Reserve all pages except the last one so exhaustion can be tested quickly.
    target.call("srv_kpalloc_MarkRegionUnusable", base, 127 * PAGE_SIZE)
    assert target.read64_at_symbol("free_pages") == 1
    assert target.call("srv_kpalloc_AllocPage") == last_page

    assert target.call("srv_kpalloc_AllocPage") == 0
    assert target.call("srv_kpalloc_AllocPage") == 0
    assert target.read64_at_symbol("free_pages") == 0

    # The allocator should recover after a page is returned.
    target.call("srv_kpalloc_FreePage", last_page)
    assert target.read64_at_symbol("free_pages") == 1
    assert target.call("srv_kpalloc_AllocPage") == last_page
    assert target.call("srv_kpalloc_AllocPage") == 0
    assert target.read64_at_symbol("free_pages") == 0


@pytest.mark.parametrize("offset", [1, PAGE_SIZE - 1])
def test_kpalloc_misaligned_free(target: QemuTarget, offset: int):
    target.run_until("srv_TestLoop")
    page = target.call("srv_kpalloc_AllocPage")
    assert page
    free_pages = target.read64_at_symbol("free_pages")
    target.break_at_function("srv_KernelPanic")

    with pytest.raises(RuntimeError, match="stopped while in a function called from GDB"):
        target.call("srv_kpalloc_FreePage", page + offset)

    frame = target._gdb_command("-stack-info-frame")["frame"]
    assert frame["func"] == "srv_KernelPanic"
    assert target.read64_at_symbol("free_pages") == free_pages


@pytest.mark.xfail(strict=True, raises=AssertionError, reason="kpalloc truncates partial bitmap words")
@pytest.mark.parametrize("page_count", [1, 65])
def test_kpalloc_partial_bitmap_word(target: QemuTarget, page_count: int):
    base = _init_small_allocator(target, page_count * PAGE_SIZE)
    target.call("srv_kpalloc_MarkRegionUnusable", base, (page_count - 1) * PAGE_SIZE)

    assert target.read64_at_symbol("free_pages") == 1
    assert target.call("srv_kpalloc_AllocPage") == base + (page_count - 1) * PAGE_SIZE
    assert target.call("srv_kpalloc_AllocPage") == 0
    assert target.read64_at_symbol("free_pages") == 0


@pytest.mark.xfail(strict=True, raises=AssertionError, reason="kpalloc decrements free_pages for already-reserved pages")
def test_kpalloc_overlapping_reservations(target: QemuTarget):
    base = _init_small_allocator(target, 64 * PAGE_SIZE)
    target.call("srv_kpalloc_MarkRegionUnusable", base, 2 * PAGE_SIZE)
    target.call("srv_kpalloc_MarkRegionUnusable", base + PAGE_SIZE, 2 * PAGE_SIZE)

    assert target.call("srv_kpalloc_AllocPage") == base + 3 * PAGE_SIZE
    assert target.read64_at_symbol("free_pages") == 60


def test_kpalloc_all_pages_reserved(target: QemuTarget):
    base = _init_small_allocator(target, 64 * PAGE_SIZE)
    target.call("srv_kpalloc_MarkRegionUnusable", base, 64 * PAGE_SIZE)

    assert target.read64_at_symbol("free_pages") == 0
    assert target.call("srv_kpalloc_AllocPage") == 0
    assert target.read64_at_symbol("free_pages") == 0


@pytest.mark.xfail(strict=True, raises=AssertionError, reason="kpalloc increments free_pages for invalid aligned frees")
@pytest.mark.parametrize("invalid_free", ["double_free", "past_end"])
def test_kpalloc_invalid_aligned_free(target: QemuTarget, invalid_free: str):
    base = _init_small_allocator(target, 64 * PAGE_SIZE)

    if invalid_free == "double_free":
        page = target.call("srv_kpalloc_AllocPage")
        assert page == base
        target.call("srv_kpalloc_FreePage", page)
    else:
        page = base + 64 * PAGE_SIZE

    free_pages = target.read64_at_symbol("free_pages")
    target.break_at_function("srv_KernelPanic")

    # Invalid pages must leave accounting unchanged, whether rejected by a
    # panic or simply ignored by the allocator.
    try:
        target.call("srv_kpalloc_FreePage", page)
    except RuntimeError as error:
        if "stopped while in a function called from GDB" not in str(error):
            raise
        frame = target._gdb_command("-stack-info-frame")["frame"]
        if frame["func"] != "srv_KernelPanic":
            raise

    assert target.read64_at_symbol("free_pages") == free_pages
