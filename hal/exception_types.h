/****************************************************************
 * @file    exception_types.h
 * @brief   Platform independent exception types
 *
 * @copyright SPDX-License-Identifier: GPL-3.0-or-later
 ****************************************************************/

typedef enum
{
    SRV_EXCEPTION_CAUSE_UNALIGNED_INSTRUCTION,    /**< An instruction fetch was attempted at an unaligned address */
    SRV_EXCEPTION_CAUSE_INSTRUCTION_ACCESS_FAULT, /**< An access fault occurred on instruction fetch */
    SRV_EXCEPTION_CAUSE_ILLEGAL_INSTRUCTION,      /**< An illegal instruction was executed */
    SRV_EXCEPTION_CAUSE_BREAKPOINT_REACHED,       /**< A breakpoint has been reached */
    SRV_EXCEPTION_CAUSE_UNALIGNED_LOAD,           /**< A load from an unaligned address was attempted */
    SRV_EXCEPTION_CAUSE_LOAD_FAULT,               /**< A load fault occurred */
    SRV_EXCEPTION_CAUSE_PAGE_FAULT,               /**< A page fault occurred */
    SRV_EXCEPTION_CAUSE_UNKNOWN,                  /**< The cause of the exception is unknown/spurious */
} srv_hal_exception_cause_t;
