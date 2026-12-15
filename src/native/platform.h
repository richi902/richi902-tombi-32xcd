#ifndef PLATFORM_H
#define PLATFORM_H
#include "renderer.h"
#define REG16(a) (*(volatile uint16_t *)(uintptr_t)(a))
#define REG32(a) (*(volatile uint32_t *)(uintptr_t)(a))
#define COMM(n) REG16(0x20004020+(n))
#define VDP_MODE REG16(0x20004100)
#define VDP_FB REG16(0x2000410a)
#define FB ((volatile uint16_t *)0x24000000)
#define UNCACHED(p) ((void *)((uintptr_t)(p)|0x20000000u))
enum { PAD_UP=1,PAD_DOWN=2,PAD_LEFT=4,PAD_RIGHT=8,PAD_B=16,PAD_C=32,
    PAD_A=64,PAD_START=128,PAD_Z=256,PAD_Y=512,PAD_X=1024,PAD_MODE=2048 };
typedef struct { uint32_t ticks; uint16_t previous; } Timer;
unsigned platform_vblank_hz(void);
uint32_t stack_highwater(unsigned cpu);
void stack_mark(unsigned cpu);
void timer_init(Timer *);
uint32_t timer_read(Timer *);
void timer_heartbeat(void *);
uint32_t vblanks(void);
uint16_t pad_read(void);
void text(unsigned row,const char *);
void text_number(unsigned row,const char *,uint32_t);
void video_init(void);
void video_clear(void);
void video_flip(void);
void fatal(unsigned);
#endif
