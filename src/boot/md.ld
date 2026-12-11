OUTPUT_ARCH(m68k)
MEMORY {
 rom (rx) : ORIGIN = 0x00880000, LENGTH = 4M
 ram (rwx) : ORIGIN = 0x00FF0000, LENGTH = 60K
}
SECTIONS {
 .text 0x008803F0 : {
   *(.text.keepboot) *(.text .text.*) *(.rodata .rodata.*)
   . = ALIGN(2); __text_end = .;
 } > rom
 .data 0x00FF0000 : AT(LOADADDR(.text)+SIZEOF(.text)) {
   __data_start = .; *(.data .data.*)
   . = ALIGN(2); __data_end = .;
 } > ram
 __data_size = SIZEOF(.data);
 .bss (NOLOAD) : { *(.bss .bss.*) *(COMMON) . = ALIGN(2); __bss_end = .; } > ram
 ASSERT(__bss_end < 0xFFFF00, "MD stack guard collision")
 /DISCARD/ : { *(.comment) *(.eh_frame*) *(.note*) }
}
