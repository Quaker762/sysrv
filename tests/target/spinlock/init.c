/**
 * @file    init.c
 * @brief   Spinlock test program
 *
 * @copyright SPDX-License-Identifier: GPL-3.0-or-later
 *
 * Copyright (C) 2026 Jesse Buhagiar
 */

#include <arch/arch.h>
#include <lock/spinlock.h>

spinlock_t test_lock;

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
    (void)boot_info;

    /*
     * Put the program into an infinite loop so that the debugger can
     * call inferior functions
     */
    srv_TestLoop();

    return SRV_ARCH_INIT_SUCCESS;
}
