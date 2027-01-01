/**
 * @file    test.c
 * @brief   FDT (Flattened Device Tree) test runner
 *
 * @copyright SPDX-License-Identifier: GPL-3.0-or-later
 *
 * Copyright (C) 2026 Jesse Buhagiar
 */

#include <arch/arch.h>
#include <drivers/fdt/fdt.h>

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
        return SRV_ARCH_INIT_SUCCESS;
    }

    /*
     * Put the program into an infinite loop so that the debugger can
     * call inferior functions
     */
    srv_TestLoop();

    return SRV_ARCH_INIT_SUCCESS;
}
