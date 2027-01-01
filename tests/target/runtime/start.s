#
# Entry point for test related code
#

#
# Kernel entry point from OpenSBI
#
# a0 - Hart ID
# a1 - FDT address
#
_start:
    #
    # Only perform init if the Hart ID is 0 and park
    # any other Harts
    #
    lui t0, 0
    mv tp, a0 # Store the number of this CPU in the $tp register (which is unused by the Kernel)
    bne a0, t0, _boot_ParkHart
    # Initialize the stack and reserve an aligned srv_boot_info_t.
    la sp, __kernel_stack_top
    addi sp, sp, -32

    # The standalone runtime is linked at its physical load address.
    la t0, _start
    li t1, 0x80000000
    sd t0, 0(sp)               # kernel_physical_address
    sub t0, t0, t1
    sd t0, 8(sp)               # kernel_load_offset
    sd a1, 16(sp)              # fdt_ptr
    sd t1, 24(sp)              # physical_memory_base

    # Pass the boot information structure to the test initialization routine.
    mv a0, sp
    call srv_arch_Init

    # If the Kernel returns then we need to stop here so we don't crash
    j .

_boot_ParkHart:
    j .
