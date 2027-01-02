/**
 * @file    init.c
 * @brief   kpalloc test program
 *
 * @copyright SPDX-License-Identifier: GPL-3.0-or-later
 *
 * Copyright (C) 2026 Jesse Buhagiar
 */

#include <arch/arch.h>
#include <drivers/fdt/fdt.h>
#include <mm/phys/kpalloc.h>

[[gnu::noinline, noreturn]] void srv_TestLoop(void);

void srv_TestLoop(void)
{
    for (;;)
    {
        __asm__ volatile("nop");
    }
}

srv_arch_init_result_t srv_arch_Init(srv_boot_info_t* boot_info)
{
    const bool fdt_init_ok = srv_fdt_Init(boot_info->fdt_ptr);
    if (fdt_init_ok == false)
    {
        return SRC_ARCH_INIT_DEVICE_TREE_INVALID;
    }

    const size_t memory_size = srv_fdt_GetMemorySize();
    srv_kpalloc_InitPageAllocator(boot_info->physical_memory_base, memory_size);

    /*
     * We need to mark a few regions as unusable, namely:
     *
     * 1. The FDT
     * 2. The eternal heap (part of the Kernel image in the linker map)
     * 3. The Kernel image itself
     * 4. The reserved memory regions in the FDT
     */
    const size_t fdt_size = ((srv_fdt_GetFDTSize() + SRV_PAGE_SIZE - 1) / SRV_PAGE_SIZE) * SRV_PAGE_SIZE; /* Make sure this is rounded to a page size */
    srv_kpalloc_MarkRegionUnusable((srv_physical_address_t)boot_info->fdt_ptr, fdt_size);

    extern srv_physical_address_t __kernel_end;

    const srv_physical_address_t kernel_phys_start    = boot_info->kernel_physical_address;
    const size_t                 kernel_region_length = (srv_physical_address_t)&__kernel_end - kernel_phys_start;
    srv_kpalloc_MarkRegionUnusable(kernel_phys_start, kernel_region_length);

    /* Mark the reserved regions as unusable by the PMM */
    const size_t reserved_region_count = srv_fdt_GetReservedRegionCount();
    for (size_t i = 0ULL; i < reserved_region_count; i++)
    {
        fdt_reserved_memory_region_t reserved_region = {0};

        srv_fdt_GetReservedMemoryRegion(i, &reserved_region);
        srv_kpalloc_MarkRegionUnusable(reserved_region.base, reserved_region.length);
    }

    /*
     * Put the program into an infinite loop so that the debugger can
     * call inferior functions
     */
    srv_TestLoop();

    return SRV_ARCH_INIT_SUCCESS;
}
