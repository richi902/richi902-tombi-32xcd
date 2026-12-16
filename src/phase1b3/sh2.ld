OUTPUT_ARCH(sh)
MEMORY { sdram (rwx) : ORIGIN = 0x06000000, LENGTH = 0x40000 }
SECTIONS {
 .text 0x06000000 : { KEEP(*(.text.start)) *(.text .text.*) *(.rodata .rodata.*) . = ALIGN(4); } > sdram
 .data : { *(.data .data.*) } > sdram
 ASSERT(. <= 0x06007FFC,"SH2 code exceeds Tombi transfer image")
 .marker 0x06007FFC : { LONG(0x54314233) } > sdram
 .bss (NOLOAD) : { __bss_start = .; *(.bss .bss.*) *(COMMON) . = ALIGN(16); __end = .; } > sdram
 ASSERT(__end<=0x06038000,"SH2 state overlaps 32KiB stacks")
 /DISCARD/ : { *(.comment) *(.note*) *(.eh_frame*) }
}
