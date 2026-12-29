/**
 * @file    vmm.h
 * @brief   Virtual Memory Manager
 *
 * @copyright SPDX-License-Identifier: GPL-3.0-or-later
 *
 * Copyright (C) 2026 Jesse Buhagiar
 */

#pragma once

#include <hal.h>

#define SRV_VMM_PAGE_FLAGS_WRITE   (1U << 0U)
#define SRV_VMM_PAGE_FLAGS_READ    (1U << 1U)
#define SRV_VMM_PAGE_FLAGS_EXECUTE (1U << 2U)
#define SRV_VMM_PAGE_FLAGS_USER    (1U << 3U)

typedef enum
{
    SRV_VMM_SUCCESS = 0,
    SRV_VMM_INVALID_ARGUMENT,
    SRV_VMM_MISALIGNED_ADDRESS,
    SRV_VMM_OUT_OF_MEMORY,
    SRV_VMM_ALREADY_MAPPED,
    SRV_VMM_NOT_MAPPED,
} srv_vmm_result_t;

/**
 * @brief Initialize the VMM subsystem
 */
void vmm_Init(void);

/**
 * @brief
 *
 * @param[in] page_table
 * @param[in] va
 * @param[in] pa
 * @param[in] flags
 *
 * @return @ref SRV_VMM_SUCCESS if the page is successfully mapped into the given page table
 * @return @ref SRV_VMM_INVALID_ARGUMENT if @c page_table is @c NULL
 * @return @ref SRV_VMM_MISALIGNED_ADDRESS if @c va or @c pa is not on a page boundary
 */
srv_vmm_result_t vmm_MapPage(page_table_t* page_table, srv_virtual_address_t va, srv_physical_address_t pa, uint8_t flags);

/**
 * @brief Map a contiguous region into a page table
 *
 * @param[in] page_table
 * @param[in] va
 * @param[in] pa
 * @param[in] length
 * @param[in] flags
 *
 * @return srv_vmm_result_t
 */
srv_vmm_result_t vmm_MapRegion(page_table_t* page_table, srv_virtual_address_t va, srv_physical_address_t pa, size_t length, uint8_t flags);
