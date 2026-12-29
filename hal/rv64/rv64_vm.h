/****************************************************************
 * @file    rv64_vm.h
 * @brief   RV64 MMU/Virtual Memory macros
 *
 * @copyright SPDX-License-Identifier: GPL-3.0-or-later
 ****************************************************************/

#pragma once

#define RV64_SV39_VPN2_BITP  30ULL
#define RV64_SV39_VPN1_BITP  21ULL
#define RV64_SV39_VPN0_BITP  12ULL

#define RV64_SV39_VPN_MASK   0x1FFULL

#define RV64_SV39_MAX_LEVELS 3UL
