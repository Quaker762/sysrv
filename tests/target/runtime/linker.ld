/*
 * Linker script for standalone RV64 kernel tests on QEMU virt.
 * SPDX-License-Identifier: GPL-3.0-or-later
 */

OUTPUT_FORMAT(elf64-littleriscv)
OUTPUT_ARCH(riscv)
ENTRY(_start)

/* Leave the first 2 MiB of the default 128 MiB RAM for OpenSBI. */
MEMORY
{
    RAM (rwx) : ORIGIN = 0x80200000, LENGTH = 126M
}

PHDRS
{
    text PT_LOAD FLAGS(5); /* Read and execute */
    data PT_LOAD FLAGS(6); /* Read and write */
}

SECTIONS
{
    .text :
    {
        /* start.s currently declares _start as a local symbol. */
        PROVIDE(_start = .);
        KEEP(*start.*(.init .text))
        KEEP(*(.init .init.*))
        *(.text .text.*)
    } > RAM :text

    .rodata ALIGN(8) :
    {
        *(.rodata .rodata.* .srodata .srodata.*)
        *(.eh_frame .eh_frame.*)
    } > RAM :text

    .data ALIGN(4K) :
    {
        PROVIDE(__global_pointer$ = . + 0x800);
        *(.sdata .sdata.* .sdata2 .sdata2.*)
        *(.data .data.*)
        *(.got .got.*)
    } > RAM :data

    .bss ALIGN(8) (NOLOAD) :
    {
        __kernel_bss_start = .;
        *(.sbss .sbss.* .bss .bss.*)
        *(COMMON)
        . = ALIGN(8);
        __kernel_bss_end = .;
    } > RAM :data

    .stack ALIGN(16) (NOLOAD) :
    {
        __kernel_stack_bottom = .;
        . += 4K;
        __kernel_stack_top = .;
    } > RAM :data

    /* Reserve space for srv_kalloc_EternalAlloc() when linked into a test. */
    .heap ALIGN(4K) (NOLOAD) :
    {
        __kalloc_eternal_start = .;
        . += 1M;
        __kalloc_eternal_end = .;
    } > RAM :data

    __kernel_end = .;
}
