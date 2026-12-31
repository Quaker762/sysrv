/****************************************************************
 * @file    paging.h
 * @brief   RV64 Paging types
 *
 * @copyright SPDX-License-Identifier: GPL-3.0-or-later
 ****************************************************************/

#ifndef PAGING_H
#define PAGING_H

#include <stdint.h>

#define SRV_PAGING_PTE_PER_TABLE       512UL /**< Number of Page Table Entries in a Page Table */

#define SRV_PAGING_PTE_OFFSET_SHIFT    12UL /**< Number of bits that make up the offset field of the Virtual Address */
#define SRV_PAGING_PTE_PAGE_SHIFT      10UL /**< Page shift */

#define SRV_PAGE_SIZE                  4096ULL /**< The size of a single page */

#define SRV_PAGING_DIRECT_MAP_BASE     (uintptr_t)0xFFFFFFC000000000ULL
#define SRV_PAGING_IOMAP_BASE          (uintptr_t)0xFFFFFFE000000000ULL
#define SRV_PAGING_KERNEL_VIRTUAL_BASE (uintptr_t)0xFFFFFFFF80000000ULL

typedef uint64_t           page_table_entry_t;                     /** Page Table Entry typedef */
typedef page_table_entry_t page_table_t[SRV_PAGING_PTE_PER_TABLE]; /** Page Table Typedef */

/**
 * @brief VM System Memory Fence. Ensures that the cache is flushed to new addresses are seen
 *
 */
static inline void srv_VMFence(void)
{
    asm volatile("sfence.vma" ::
                 : "memory");
}

/**
 * @brief Rounds up @c size to the next multiple of the page size
 *
 * @param[in] size
 *
 * @return The value of @c size rounded to the next page
 */
static inline size_t srv_RoundToPageSize(const size_t size)
{
    return ((size + SRV_PAGE_SIZE - 1ULL) & ~(SRV_PAGE_SIZE - 1ULL));
}

static inline bool srv_IsPageAligned(const size_t size)
{
    /* Check if the size is aligned to a page bounday */
    const bool page_aligned = (size & (SRV_PAGE_SIZE - 1ULL));

    return page_aligned
}

#endif
