OUTPUT_ARCH(sh)
MEMORY {
 rom (rx) : ORIGIN = 0x02000000, LENGTH = 4M
 ram (rwx) : ORIGIN = 0x06000000, LENGTH = 224K
}
SECTIONS {
 .text 0x02000000 : AT(0) {
   *(.text.bootrom)
   . = ALIGN(16);
   *(.rodata .rodata.*)
   *(.assets)
   . = ALIGN(16);
   _stext = . - 0x02000000;
 } > rom
 /* BIOS copies vectors + hot code + initialized data into SDRAM. */
 .data 0x06000000 : AT(_stext) {
   *(.data.boot)
   *(.text .text.*)
   *(.data .data.*)
   . = ALIGN(16);
   __INIT_SECTION__ = .; SHORT(0x000B) SHORT(0x0009)
   __FINI_SECTION__ = .; SHORT(0x000B) SHORT(0x0009)
   . = ALIGN(16);
 } > ram
 _sdata = SIZEOF(.data);
 .bss (NOLOAD) : {
   __bss_start = .;
   *(.bss .bss.*) *(COMMON)
   . = ALIGN(16); __end = .;
 } > ram
 __rom_size = _stext + _sdata;
 ASSERT(__rom_size <= 0x400000, "ROM exceeds EverDrive V1 4 MiB")
 ASSERT(__end <= 0x06038000, "SDRAM enters stack guard region")
 ASSERT(_sdata <= 0x40000, "BIOS copy exceeds SDRAM")
 /DISCARD/ : { *(.comment) *(.eh_frame*) *(.note*) }
}
