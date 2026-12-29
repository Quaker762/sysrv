/****************************************************************
 * @file    sv39_vm.c
 * @brief   RV64 Sv39 Virtual Memory Functions
 *
 * @copyright SPDX-License-Identifier: GPL-3.0-or-later
 ****************************************************************/

#include <hal.h>

#include "rv64_vm.h"
#include "paging.h"

#include <string.h>

#define RV64_PTE_VALID   (1ULL << 0ULL) /**< Sv39 PTE Valid bit */
#define RV64_PTE_READ    (1ULL << 1ULL) /**< Sv39 PTE Read bit */
#define RV64_PTE_WRITE   (1ULL << 2ULL) /**< Sv39 PTE Write bit */
#define RV64_PTE_EXECUTE (1ULL << 3ULL) /**< Sv39 PTE Execute bit */
#define RV64_PTE_DIRTY   (1ULL << 7ULL) /**< Sv39 PTE Dirty flag */

/**
 * @brief Walk an RV64 SV39 page table given a Virtual Address, and determine the state of it
 *
 * @param[in] page_table
 * @param[in] va
 * @param[in] alloc_fn
 * @param[in] found_pte
 *
 * @return @ref SRV_HAL_PT_WALK_RESULT_MAPPED if there is a physical page backing @c va
 * @return @ref SRV_HAL_PT_WALK_RESULT_UNMAPPED if there is no physical page backing @c va
 * @return @ref SRV_HAL_PT_WALK_RESULT_NOMEM if the call to @c alloc_fn returns @c NULL
 */
static srv_hal_pt_walk_result_t rv64_WalkPageTable(page_table_t* page_table, srv_virtual_address_t va, page_alloc_fn_t alloc_fn, page_table_entry_t** found_pte);

static inline uint64_t rv64_GetVPN2(const srv_virtual_address_t va)
{
    return (va >> RV64_SV39_VPN2_BITP) & RV64_SV39_VPN_MASK;
}

static inline uint64_t rv64_GetVPN1(const srv_virtual_address_t va)
{
    return (va >> RV64_SV39_VPN1_BITP) & RV64_SV39_VPN_MASK;
}

static inline uint64_t rv64_GetVPN0(const srv_virtual_address_t va)
{
    return (va >> RV64_SV39_VPN0_BITP) & RV64_SV39_VPN_MASK;
}

static inline srv_physical_address_t rv64_PTEToPhysAddr(const page_table_entry_t* pte)
{
    return (((*pte) >> 10ULL) & 0xFFFFFFFFFFFULL) << 12ULL;
}

static srv_hal_pt_walk_result_t rv64_WalkPageTable(page_table_t* page_table, srv_virtual_address_t va, page_alloc_fn_t alloc_fn, page_table_entry_t** found_pte)
{
    /* Get the Page Index number for each level */
    const uint64_t vpn[RV64_SV39_MAX_LEVELS] = {rv64_GetVPN0(va), rv64_GetVPN1(va), rv64_GetVPN2(va)};

    /* Start at level 2 and walk the page tables */
    page_table_t* curr_table = page_table;
    for (int32_t level = RV64_SV39_MAX_LEVELS - 1; level >= 0; level--)
    {
        /* Get the page table entry for this level */
        page_table_entry_t* pte = &(*curr_table)[vpn[level]];

        /* Is this a leaf (meaning it's a Gigapage)? */
        if (srv_hal_IsPTELeaf(pte))
        {
            /* Return it. It's mapped */
            *found_pte = pte;

            return SRV_HAL_PT_WALK_RESULT_MAPPED;
        }

        if (srv_hal_IsPTEValid(pte) == false)
        {
            /* If this is the lowest level, then indicate we have an empty slot */
            if (level == 0ULL)
            {
                *found_pte = pte;

                return SRV_HAL_PT_WALK_RESULT_UNMAPPED;
            }

            /* If we have a level greater than zero, attempt to allocate a page */
            if (alloc_fn != NULL)
            {
                void* allocated_page = alloc_fn();

                /* If this fails then return the error and let the caller deal with it */
                if (allocated_page == NULL)
                {
                    return SRV_HAL_PT_WALK_RESULT_NOMEM;
                }

                /* Set the current table and zeroize it */
                curr_table = srv_hal_PhysToVirt((srv_physical_address_t)allocated_page);
                (void)memset(curr_table, 0, SRV_PAGING_PTE_PER_TABLE * sizeof(page_table_entry_t));

                /* Set the address in the PTE */
                *pte = (((uintptr_t)allocated_page >> SRV_PAGING_PTE_OFFSET_SHIFT) << SRV_PAGING_PTE_PAGE_SHIFT) | RV64_PTE_VALID;
            }
        }
        else
        {
            /* Get the next table and continue onwards */
            curr_table = srv_hal_PhysToVirt(rv64_PTEToPhysAddr(pte));
        }
    }

    return SRV_HAL_PT_WALK_RESULT_INVALID;
}

void srv_hal_MarkPTEValid(page_table_entry_t* pte)
{
    *pte |= RV64_PTE_VALID;
}

void srv_hal_MarkPTEReadable(page_table_entry_t* pte)
{
    *pte |= RV64_PTE_READ;
}

void srv_hal_MarkPTEWritable(page_table_entry_t* pte)
{
    *pte |= RV64_PTE_WRITE;
}

void srv_hal_MarkPTEExecutable(page_table_entry_t* pte)
{
    *pte |= RV64_PTE_EXECUTE;
}

bool srv_hal_IsPTEDirty(const page_table_entry_t* pte)
{
    return (*pte & RV64_PTE_DIRTY) != 0ULL;
}

bool srv_hal_IsPTEValid(const page_table_entry_t* pte)
{
    return (*pte & RV64_PTE_VALID) != 0ULL;
}

bool srv_hal_IsPTELeaf(const page_table_entry_t* pte)
{
    const bool are_rwx_bits_set = (*pte & (RV64_PTE_READ | RV64_PTE_WRITE | RV64_PTE_EXECUTE)) != 0ULL;
    const bool is_valid         = (*pte & RV64_PTE_VALID) != 0ULL;

    return (are_rwx_bits_set && is_valid);
}

page_table_entry_t* srv_hal_WalkPageTable(const page_table_t* page_table, srv_virtual_address_t va)
{
    page_table_entry_t* pte;

    /* If we walk the page table and the page is mapped, then return the PTE */
    if (rv64_WalkPageTable((page_table_t*)page_table, va, NULL, &pte) == SRV_HAL_PT_WALK_RESULT_MAPPED)
    {
        return pte;
    }

    return NULL;
}

srv_hal_pt_walk_result_t srv_hal_EnsurePage(page_table_t* page_table, srv_virtual_address_t va, page_alloc_fn_t alloc_page, page_table_entry_t** pte)
{
    /* Just walk the page table and return the result */
    return rv64_WalkPageTable(page_table, va, alloc_page, pte);
}

void* srv_hal_PhysToVirt(srv_physical_address_t pa)
{
    /* Add the base virtual address onto the physical address */
    const uintptr_t va = (pa + SRV_PAGING_KERNEL_REGION_BASE);

    /* Perform cast-fu*/
    void* va_as_ptr = (void*)va;

    return va_as_ptr;
}

srv_physical_address_t srv_hal_VirtToPhys(const void* va)
{
    /* Perform cast-fu to get turn va into a uintptr_t (so we can do math on it) */
    const uintptr_t va_as_uintptr = (uintptr_t)va - SRV_PAGING_KERNEL_REGION_BASE;

    return (srv_physical_address_t)va_as_uintptr;
}
