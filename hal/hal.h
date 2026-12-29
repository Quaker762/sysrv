/****************************************************************
 * @file    hal.h
 * @brief   SysRV HAL API header
 *
 * @details This header contains function declarations that
 *          <b>must</b> be implemented to support the Kernel
 *          for a given processor platform
 *
 * @copyright SPDX-License-Identifier: GPL-3.0-or-later
 ****************************************************************/

#ifndef HAL_H
#define HAL_H

#include <stdint.h>
#include <stddef.h>

#include <exception_types.h>

#if defined(__SYSRV_ARCH_RV64__)
#include <rv64/paging.h>
#include <rv64/rv64_proc.h>
#endif

#define SYSRV_MAX_CPUS 8UL /**< Max number of logical CPUs we support. FIXME: This should probably be dynamic */

typedef uintptr_t srv_physical_address_t; /**< Physical Address type, aliased to @c uintptr_t */
typedef uintptr_t srv_virtual_address_t;  /**< Virtual Address type, aliased to @c uintptr_t */

typedef void (*trap_handler_t)(void);

typedef void* (*page_alloc_fn_t)(void);

/**
 * @brief Page table walk result codes
 */
typedef enum
{
    SRV_HAL_PT_WALK_RESULT_MAPPED,   /**< The virtual address has a physical page mapped to it */
    SRV_HAL_PT_WALK_RESULT_UNMAPPED, /**< The virtual address does not have a physical page mapped to it */
    SRV_HAL_PT_WALK_RESULT_NOMEM,    /**< Physical memory exhausted. The page allocator returned @c NULL */
    SRV_HAL_PT_WALK_RESULT_INVALID,  /**< The walk result is invalid/indeterminate */
} srv_hal_pt_walk_result_t;

/**
 * @brief Unmask interrupts from being generated on the processor
 */
void srv_hal_EnableInterrupts(void);

/**
 * @brief Unmask interrupts from being generated on the processor
 */
void srv_hal_DisableInterrupts(void);

/**
 * @brief Mark a page table entry as valid
 *
 * @param[in] pte Pointer to the Page Table Entry
 */
void srv_hal_MarkPTEValid(page_table_entry_t* pte);

/**
 * @brief Determine if a PTE is a leaf (not a Page Directory)
 *
 * @param[in] pte The page table entry to query
 *
 * @return true  The Page Table entry is a leaf
 * @return false The Page Table entry is a directory entry
 */
bool srv_hal_IsPTELeaf(const page_table_entry_t* pte);

/**
 * @brief Mark a Page Table Entry as readable
 *
 * @param[in] pte Pointer to the Page Table Entry
 */
void srv_hal_MarkPTEReadable(page_table_entry_t* pte);

/**
 * @brief Marks a Page Table Entry as writable
 *
 * @param[in] pte Pointer to the Page Table Entry
 */
void srv_hal_MarkPTEWritable(page_table_entry_t* pte);

/**
 * @brief Marks a Page Table Entry as executable
 *
 * @param[in] pte Pointer to the Page Table Entry
 */
void srv_hal_MarkPTEExecutable(page_table_entry_t* pte);

/**
 * @brief Gets the Dirty status of a Page Table Entry
 *
 * @param[in] pte Pointer to the Page Table Entry
 *
 * @return @c true  if the PTE's "dirty" flag is set
 * @return @c false if the PTE's "dirty" flag is unset
 */
bool srv_hal_IsPTEDirty(const page_table_entry_t* pte);

/**
 * @brief Determines if a given Page Table Entry is valid or not
 *
 * @param[in] pte Pointer to the Page Table Entry
 *
 * @return true     The page table entry is valid
 * @return false    The page table entry is invalid
 */
bool srv_hal_IsPTEValid(const page_table_entry_t* pte);

/**
 * @brief Get the physical address of a page table entry
 *
 * @param[in] pte The page table entry to get the physical address
 *
 * @return Physical address of the PTE
 */
srv_physical_address_t srv_hal_GetPTEPhysAddr(const page_table_entry_t* pte);

/**
 * @brief Set the physical address of a page table entry
 *
 * @param[in] pte The page table entry to set the Physical Address of
 * @param[in] pa  The physical address to set
 */
void srv_hal_SetPTEAddress(page_table_entry_t* pte, srv_physical_address_t pa);

/**
 * @brief Write a character to the debug terminal
 *
 * @param[in] c The character to write to the debug terminal
 */
void srv_hal_WriteDebugChar(char c);

/**
 * @brief Get the ID of the currently executing CPU
 *
 * @return The number of the executing CPU
 */
uint32_t srv_hal_GetExecutingCPU(void);

/**
 * @brief Get a pointer to the currently executing CPU's context struct
 *
 * @return Pointer to the current CPU's context
 */
srv_cpu_context_t* srv_hal_GetCurrentContextStruct(void);

/**
 * @brief Save the current executing processor's context to
 *        its CPU control block
 */
void srv_hal_SaveCPUContext(void);

/**
 * @brief Install the trap handler
 *
 * @param[in] handler Function pointer to the trap handler
 */
void srv_hal_InstallTrapHandler(const trap_handler_t* handler);

/**
 * @brief Decode the exception cause given a processor context
 *
 * @param[in] context             The context to decode an exception cause from
 * @param[out] was_in_kernel_mode Boolean set by the function indicating if the exception happened in Supervisor (Kernel) mode
 *
 * @return @ref srv_hal_exception_cause_t indicating the cause of the exception
 */
srv_hal_exception_cause_t srv_hal_GetExceptionCause(const srv_cpu_context_t* const context, bool* was_in_kernel_mode);

/**
 * @brief Get a string version of the exception cause
 *
 * @param[in] cause The cause of the exception
 *
 * @return A string representation of the @c srv_hal_exception_cause_t
 */
char* srv_hal_GetExceptionString(const srv_hal_exception_cause_t cause);

/**
 * @brief Walk a page table to find the page table entry for a virtual address
 *
 * @param[in] page_table The page table to walk
 * @param[in] va         The Virtual Address to query
 *
 * @return Pointer to a @ref page_table_entry_t if it exists for @c va
 * @return @c NULL if the given page table entry is unmapped or cannot be found
 */
page_table_entry_t* srv_hal_WalkPageTable(const page_table_t* page_table, srv_virtual_address_t va);

/**
 * @brief
 *
 * @param[in]  page_table
 * @param[in]  va
 * @param[in]  alloc_page
 * @param[out] pte
 *
 * @return srv_hal_pt_walk_result_t
 */
srv_hal_pt_walk_result_t srv_hal_EnsurePage(page_table_t* page_table, srv_virtual_address_t va, page_alloc_fn_t alloc_page, page_table_entry_t** pte);

/**
 * @brief Convert a physical address to a Virtual Address
 *
 * @param[in] pa The physical address to convert
 *
 * @return @c void pointer to the address that can be dereferenced
 */
void* srv_hal_PhysToVirt(srv_physical_address_t pa);

/**
 * @brief Convert a virtual address to a Physical Address
 *
 * @param[in] va @c void pointer to the address to convert
 *
 * @return An @c srv_physical_address_t containing the converted physical address
 */
srv_physical_address_t srv_hal_VirtToPhys(const void* va);

#endif
