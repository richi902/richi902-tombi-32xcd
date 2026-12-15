#include "platform.h"
static unsigned bank;
static uint32_t last_present;
static int command(uint16_t c,uint16_t value) {
    uint32_t n=2000000;
    while(COMM(0) && --n) {}
    if(!n)return 0;
    COMM(2)=value;COMM(0)=c;n=2000000;
    while(COMM(0) && --n) {}
    return n!=0;
}
unsigned platform_vblank_hz(void) {
    if(!command(0x0400,0))fatal(10);
    return COMM(2)==50?50:60;
}
/* Seed only unused space below this CPU's live stack, through cache-through.
   128 bytes are excluded below SP for this routine's own temporaries. Peaks
   are conservative to that margin and marker collisions remain possible. */
void stack_mark(unsigned cpu) {
    uintptr_t sp,low=cpu?0x2603c040u:0x26038040u;
    volatile uint32_t *p=(volatile uint32_t *)low;
    __asm__ volatile("mov r15,%0":"=r"(sp));
    sp=(sp|0x20000000u)-128u;
    while((uintptr_t)p<sp)*p++=0x53544b50u;
}
uint32_t stack_highwater(unsigned cpu) {
    uintptr_t low=cpu?0x2603c040u:0x26038040u,top=cpu?0x26040000u:0x2603c000u;
    volatile uint32_t *p=(volatile uint32_t *)low;
    while((uintptr_t)p<top && *p==0x53544b50u)++p;
    return top-(uintptr_t)p;
}
void timer_init(Timer *t) {
    *(volatile uint8_t *)0xfffffe10=1; /* interrupts off, reserved bit 0 stays 1 */
    (void)*(volatile uint8_t *)0xfffffe11;
    *(volatile uint8_t *)0xfffffe11=0; /* no clear-on-compare, clear pending flags */
    *(volatile uint8_t *)0xfffffe16=2; /* FRT CPU/128, polled at least once/scanline */
    *(volatile uint8_t *)0xfffffe12=0;
    *(volatile uint8_t *)0xfffffe13=0;
    t->ticks=0;t->previous=0;
}
uint32_t timer_read(Timer *t) {
    /* SH7604 manual 11.3: two byte accesses, high first latches low in TEMP. */
    uint16_t q=(uint16_t)*(volatile uint8_t *)0xfffffe12<<8;
    q|=*(volatile uint8_t *)0xfffffe13;
    t->ticks+=(uint16_t)(q-t->previous);t->previous=q;return t->ticks;
}
void timer_heartbeat(void *p) {timer_read(p);}
uint32_t vblanks(void) {
    uint16_t a,b,c,d;
    do {a=COMM(6);b=COMM(12);c=COMM(14);d=COMM(6);}while(a!=d || a&1);
    return ((uint32_t)b<<16)|c;
}
uint16_t pad_read(void) {if(!command(0x0300,0))fatal(10);return COMM(8);}
void text(unsigned row,const char *s) {
    unsigned col=0;uint16_t q;
    if(!command(0x0500,(row*64)*2))fatal(11);
    while(col++<40) {
        char ch=*s;if(ch)s++;
        if(ch>='0' && ch<='9')q=ch-'0'+2;
        else if(ch>='A' && ch<='Z')q=ch-'A'+12;
        else q=0;
        /* Plane B high priority appears over low priority 32X pixels. */
        if(!command(0x0600,q|0x8000))fatal(12);
    }
}
void text_number(unsigned row,const char *label,uint32_t value) {
    char buf[41],digits[11];unsigned n=0,i=0;
    while(*label && i<28)buf[i++]=*label++;
    do {digits[n++]='0'+value%10;value/=10;}while(value && n<10);
    while(n && i<40)buf[i++]=digits[--n];
    buf[i]=0;text(row,buf);
}
void video_flip(void) {
    uint32_t begin=vblanks(),spins=12000000;
    unsigned next=bank^1;
    while(vblanks()==last_present)if(!--spins)fatal(15);
    VDP_FB=next;
    while((VDP_FB&1)!=next) {if(vblanks()-begin>10 || !--spins)fatal(13);}
    bank=next;last_present=vblanks();
}
void video_clear(void) {
    unsigned i;for(i=256;i<256+320*224/2;i++)FB[i]=0;
}
void video_init(void) {
    unsigned b,i;uint32_t n=1000000;
    while(!(REG16(0x20004000)&0x8000) && --n) {}
    if(!n)fatal(14);
    VDP_MODE=1; /* packed pixels, 224 lines; PAL is determined by hardware */
    for(i=0;i<256;i++) {
        unsigned r=(i>>5)*31/7,g=((i>>2)&7)*31/7,bl=(i&3)*31/3;
        REG16(0x20004200+2*i)=r|(g<<5)|(bl<<10);
    }
    bank=VDP_FB&1;
    for(b=0;b<2;b++) {
        for(i=0;i<224;i++)FB[i]=256+i*160;
        video_clear();video_flip();
    }
}
void fatal(unsigned code) {
    /* No further allocations/worker reuse after a fault. COMM10 survives for probes. */
    unsigned i,bit,y,x;COMM(10)=0xe000|(code&4095);
    REG16(0x20004202)=31;REG16(0x20004204)=0x7fff;
    for(i=256;i<256+320*224/2;i++)FB[i]=0x0101;
    /* Eight binary error bars, most-significant bit on the left. */
    for(bit=0;bit<8;bit++)if(code&(128>>bit))for(y=96;y<128;y++)for(x=0;x<8;x++)FB[256+y*160+24+bit*14+x]=0x0202;
    VDP_FB=(VDP_FB&1)^1;
    for(;;) {}
}
/* Freestanding GCC may lower struct copies to these routines. */
void *memcpy(void *d,const void *s,size_t n) {uint8_t *a=d;const uint8_t *b=s;while(n--)*a++=*b++;return d;}
void *memset(void *d,int c,size_t n) {uint8_t *a=d;while(n--)*a++=(uint8_t)c;return d;}
