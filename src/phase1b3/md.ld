/* Adapted from md-cartram v0.2.0-alpha, examples/native/md.ld.
 * License and provenance: NOTICE.md. Main and every library callee live in Work RAM. */
OUTPUT_ARCH(m68k)
MEMORY {
    rom (rx) : ORIGIN = 0x880800, LENGTH = 0xF800
    ram (rwx) : ORIGIN = 0xFF1000, LENGTH = 0xD000
}
SECTIONS {
    .boot 0x880800 : { KEEP(*(.text.hot)) } > rom
    .text 0xFF1000 : AT(0x881000) {
        __code_start = .;
        *(.text .text.*) *(.rodata .rodata.*) *(.data.rel.ro*)
        . = ALIGN(4); __code_end = .;
    } > ram
    __code_load = LOADADDR(.text);
    __boot_end = ADDR(.boot)+SIZEOF(.boot)-0x880000;
    __payload_end = LOADADDR(.text)+SIZEOF(.text)-0x880000;
    .data : AT(LOADADDR(.text)+SIZEOF(.text)) { *(.data .data.*) } > ram
    .bss (NOLOAD) : { __bss_start = .; *(.bss .bss.*) *(COMMON) . = ALIGN(4); __bss_end = .; } > ram
    /DISCARD/ : { *(.comment) *(.note*) *(.eh_frame*) }
    ASSERT(SIZEOF(.boot)<=0x800,"boot overlaps RAM load image")
    ASSERT(SIZEOF(.data)==0,"startup requires zero initialized data")
    ASSERT(__bss_end<=0xFFE000,"keep 8 KiB for stack")
    ASSERT(__code_load+SIZEOF(.text)<0x890000,"MD image overlaps SH2")
}
