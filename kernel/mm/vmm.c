/**
 * @file    vmm.c
 * @brief   Implementation of @ref vmm.h
 *
 * @copyright SPDX-License-Identifier: GPL-3.0-or-later
 *
 * Copyright (C) 2026 Jesse Buhagiar
 */

#include <mm/vmm.h>
#include <mm/phys/kpalloc.h>
#include <panic.h>

#include <kstdlib/string.h>

static page_table_t* kernel_page_table;

void vmm_Init(void)
{
    kernel_page_table = srv_kpalloc_AllocPage(); /* Try to allocate a page table for the Kernel */

    /* We need to panic if this fails for whatever reason */
    if (kernel_page_table == NULL)
    {
        srv_KernelPanic("kernel_page_table == NULL on alloc!");
    }

    /* Wipe the page table */
    memset(kernel_page_table, 0, SRV_PAGE_SIZE);
}

srv_vmm_result_t vmm_MapPage(page_table_t* page_table, srv_virtual_address_t va, srv_physical_address_t pa, uint8_t flags)
{
    if (page_table == NULL)
    {
        return SRV_VMM_INVALID_ARGUMENT;
    }

    /* Make sure both va and pa are page aligned */
    if (((va & (SRV_PAGE_SIZE - 1ULL)) != 0ULL) || ((pa & (SRV_PAGE_SIZE - 1ULL)) != 0ULL))
    {
        return SRV_VMM_MISALIGNED_ADDRESS;
    }

    page_table_entry_t* pte = NULL;

    /* Ensure that this page isn't mapped and that the table has the correct levels mapped already */
    const srv_hal_pt_walk_result_t walk_result = srv_hal_EnsurePage(page_table, va, srv_kpalloc_AllocPage, &pte);
    if (walk_result == SRV_HAL_PT_WALK_RESULT_UNMAPPED)
    {
        *pte = ((pa >> SRV_PAGING_PTE_OFFSET_SHIFT) << SRV_PAGING_PTE_PAGE_SHIFT);

        /* Configure the PTE's permissions */
        if ((flags & SRV_VMM_PAGE_FLAGS_EXECUTE) != 0UL)
        {
            srv_hal_MarkPTEExecutable(pte);
        }

        if ((flags & SRV_VMM_PAGE_FLAGS_READ) != 0UL)
        {
            srv_hal_MarkPTEReadable(pte);
        }

        if ((flags & SRV_VMM_PAGE_FLAGS_WRITE) != 0UL)
        {
            srv_hal_MarkPTEWritable(pte);
        }

        /* FIXME: Userspace pages here */
    }

    return SRV_VMM_SUCCESS;
}
