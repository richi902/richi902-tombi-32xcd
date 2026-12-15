#ifndef DIAGNOSTIC_H
#define DIAGNOSTIC_H
#include <stdint.h>
#define BENCH_CASES 40
typedef struct {
    uint8_t profile,load,mode,source,work,overdraw;
} BenchConfig;
typedef struct {
    uint32_t vblanks,frame_ticks,transform_ticks,raster_ticks,sync_ticks;
    uint32_t vertices,polygons,pixels,texture_switches;
    uint16_t frames,cache_peak;
    uint16_t min_vblanks,max_vblanks;
} BenchResult;
extern const uint16_t polygon_loads[6];
BenchConfig bench_config(unsigned);
BenchConfig bench_compact_config(unsigned);
extern unsigned bench_vblank_hz;
uint32_t bench_fps100(const BenchResult *);
#endif
