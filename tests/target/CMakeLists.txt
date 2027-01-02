#
# Standalone System-RV target tests
# SPDX-License-Identifier: GPL-3.0-or-later
#

cmake_minimum_required(VERSION 3.28)

get_filename_component(SYSRV_ROOT "${CMAKE_CURRENT_LIST_DIR}/../.." ABSOLUTE)
set(CMAKE_TOOLCHAIN_FILE "${SYSRV_ROOT}/meta/cmake/rv64.cmake" CACHE FILEPATH "RV64 test toolchain")
set(CMAKE_TRY_COMPILE_TARGET_TYPE STATIC_LIBRARY)

project(system_rv_target_tests LANGUAGES C ASM)

set(CMAKE_C_STANDARD 23)
set(CMAKE_C_STANDARD_REQUIRED ON)

set(TEST_RUNTIME "${CMAKE_CURRENT_SOURCE_DIR}/runtime")
set(TEST_LINKER_SCRIPT "${TEST_RUNTIME}/linker.ld")

function(add_kernel_test name)
    add_executable(${name}
        "${TEST_RUNTIME}/start.s"
        ${ARGN}
    )

    target_include_directories(${name} PRIVATE
        "${SYSRV_ROOT}/kernel"
        "${SYSRV_ROOT}/kernel/kstdlib"
        "${SYSRV_ROOT}/hal"
    )

    target_compile_options(${name} PRIVATE
        -g3 -ggdb -Wall -Wextra -Wpedantic -Werror
    )

    target_link_options(${name} PRIVATE
        -nostdlib
        "-T${TEST_LINKER_SCRIPT}"
        # Preserve functions that are called only through GDB.
        "LINKER:--no-gc-sections"
        # The minimal runtime does not initialize the global pointer yet.
        "LINKER:--no-relax"
    )

    target_link_libraries(${name} PRIVATE gcc)

    set_target_properties(${name} PROPERTIES
        SUFFIX ".elf"
        LINK_DEPENDS "${TEST_LINKER_SCRIPT}"
    )
endfunction()

add_kernel_test(test_fdt
    fdt/init.c
    "${SYSRV_ROOT}/kernel/drivers/fdt/fdt.c"
    "${SYSRV_ROOT}/kernel/mm/kalloc.c"
    "${SYSRV_ROOT}/kernel/panic.c"
    "${SYSRV_ROOT}/kernel/kstdlib/string.c"
    "${SYSRV_ROOT}/kernel/kstdlib/stdio.c"
    "${SYSRV_ROOT}/hal/rv64/cpu.c"
    "${SYSRV_ROOT}/hal/rv64/debug.c"
    "${SYSRV_ROOT}/hal/rv64/sbicall.c"
)

add_kernel_test(test_spinlock
    spinlock/init.c
    "${SYSRV_ROOT}/hal/rv64/sbicall.c"
    "${SYSRV_ROOT}/hal/rv64/debug.c"
    "${SYSRV_ROOT}/hal/rv64/cpu.c"
    "${SYSRV_ROOT}/kernel/kstdlib/string.c"
    "${SYSRV_ROOT}/kernel/kstdlib/stdio.c"
    "${SYSRV_ROOT}/kernel/lock/spinlock.c"
    "${SYSRV_ROOT}/kernel/panic.c"
)

add_kernel_test(test_kpalloc
    kpalloc/init.c
    "${SYSRV_ROOT}/kernel/drivers/fdt/fdt.c"
    "${SYSRV_ROOT}/kernel/mm/kalloc.c"
    "${SYSRV_ROOT}/kernel/mm/phys/kpalloc.c"
    "${SYSRV_ROOT}/kernel/panic.c"
    "${SYSRV_ROOT}/kernel/kstdlib/string.c"
    "${SYSRV_ROOT}/kernel/kstdlib/stdio.c"
    "${SYSRV_ROOT}/hal/rv64/cpu.c"
    "${SYSRV_ROOT}/hal/rv64/debug.c"
    "${SYSRV_ROOT}/hal/rv64/sbicall.c"
)
