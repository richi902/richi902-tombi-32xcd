#include "diagnostic.h"
const uint16_t polygon_loads[6]={100,250,400,500,750,1000};
BenchConfig bench_config(unsigned n) {
    BenchConfig c;
    c.overdraw=n%2;n/=2;c.work=n%5;n/=5;c.source=n%2;n/=2;
    c.mode=n%3;n/=3;c.load=n%6;n/=6;c.profile=n%4;
    return c;
}
uint32_t bench_fps100(const BenchResult *r) {return r->vblanks?5000u*r->frames/r->vblanks:0;}
