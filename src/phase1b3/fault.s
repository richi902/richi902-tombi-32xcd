| Fatal exception/IRQ fallback while the native service masks interrupts.
| Header vector stubs target this Work-RAM code, never mapper-dependent ROM.
    .text
    .global tombi_native_fault
tombi_native_fault:
    move.w #0x2700,%sr
    move.l #0xE1B3,0xFF0414.l
    move.w #0xCAFF,0xA15120.l
    move.w #0xCAFF,0xA15128.l
    move.l #0xC0000000,0xC00004.l
    move.w #0x000E,0xC00000.l
.Lhold:
    bra.s .Lhold
