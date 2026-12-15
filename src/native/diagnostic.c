#include "diagnostic.h"
const uint16_t polygon_loads[6]={100,250,400,500,750,1000};
BenchConfig bench_config(unsigned n) {
    BenchConfig c;
    c.overdraw=n%2;n/=2;c.work=n%5;n/=5;c.source=n%2;n/=2;
    c.mode=n%3;n/=3;c.load=n%6;n/=6;c.profile=n%4;
    return c;
}
unsigned bench_vblank_hz=50;
uint32_t bench_fps100(const BenchResult *r) {return r->vblanks?100u*bench_vblank_hz*r->frames/r->vblanks:0;}
/* Five loads, paired ROM/SDRAM at each CPU mode, plus flat and sprites.
   Profile rotates by load; each source pair has identical render settings. */
BenchConfig bench_compact_config(unsigned n) {
    BenchConfig c={0,0,0,0,2,0}; unsigned axis=n%8;
    c.load=(n/8)%5;c.profile=c.load%4;
    if(axis<6) {c.mode=axis/2;c.source=axis%2;}
    else c.work=axis==6?0:3;
    return c;
}
