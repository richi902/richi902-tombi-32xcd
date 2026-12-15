#include "common.h"
#ifdef TOMBI_NORMAL_INT
typedef char normal_int_required[(sizeof(int)==4)?1:-1];
extern uint16_t read_joypad(uint32_t player);
#else
extern uint16_t read_joypad(uint8_t player);
#endif
/* The complete steady-state 68000 service resides in Work RAM. No ROM bus
   arbitration, CD access or cartridge mapper writes during SH2 rendering. */
static uint32_t timer=0;
static uint16_t offset=0;
__attribute__((section(".data")))
void main(void) {
    uint16_t was=0;
    for(;;) {
        uint16_t vb=(*(volatile uint16_t*)VDP_CTRL_PORT)&8;
        uint16_t cmd=*(volatile uint16_t*)MARS_COMM0;
        if(vb && !was) {
            ++timer;
            ++*(volatile uint16_t*)MARS_COMM6;
            *(volatile uint32_t*)MARS_COMM12=timer;
            ++*(volatile uint16_t*)MARS_COMM6;
        }
        was=vb;
        if(!cmd)continue;
        switch(cmd>>8) {
        case 4: *(volatile uint16_t*)MARS_COMM2=(*(volatile uint8_t*)0xa10001 & 0x40)?50:60;break;
        case 3: *(volatile uint16_t*)MARS_COMM8=read_joypad((uint8_t)cmd);break;
        case 5: offset=*(volatile uint16_t*)MARS_COMM2;break;
        case 6:
            *(volatile uint32_t*)VDP_CTRL_PORT=((uint32_t)(0x4000|((0xe000+offset)&0x3fff))<<16)|((0xe000+offset)>>14);
            *(volatile uint16_t*)VDP_DATA_PORT=*(volatile uint16_t*)MARS_COMM2;
            offset+=2;break;
        default: break;
        }
        *(volatile uint16_t*)MARS_COMM0=0;
    }
}
