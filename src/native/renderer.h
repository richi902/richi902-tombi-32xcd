#ifndef RENDERER_H
#define RENDERER_H
#include "resource.h"
#define R_MAX_TRIANGLES 2048
#define R_MAX_TEXTURES 32
#define R_CACHE_BYTES 32768
/* Q8.8 view positions/UVs, Q1.14 matrix, signed Q0 source coordinates. */
typedef struct { int16_t x,y,z; uint8_t u,v; } ModelVertex;
typedef struct { ModelVertex v[3]; uint16_t texture; uint8_t color,light; } ModelTriangle;
typedef struct { Resource pixels; uint16_t width,height; uint8_t bpp,palette[16]; } Texture;
typedef struct { const char *name; Resource triangles; uint16_t count, texture_count;
    const Texture *textures; int16_t center[3]; uint16_t radius; } Scene;
typedef struct { uint16_t width,height,colors,texture_div; const char *name; } Profile;
typedef struct { int32_t x,y,z; int16_t matrix[9]; uint16_t near_z,far_z; } Camera;
typedef struct { int16_t x,y; int32_t u,v; } ScreenVertex;
typedef struct { ScreenVertex v[3]; int32_t depth; uint16_t texture; uint8_t color,light; uint32_t order; } DrawTriangle;
typedef struct { uint32_t transformed, submitted, culled, clipped, drawn, pixels, texture_switches; } RenderStats;
typedef struct {
    DrawTriangle *triangles; uint16_t count, capacity;
    RenderStats stats; int error;
    void (*heartbeat)(void *); void *heartbeat_context;
} DrawList;
typedef struct {
    uint8_t *pixels; uint16_t stride,width,height;
    uint16_t y_first,y_end,y_step; uint8_t textures;
    const Texture *texture; uint16_t texture_count;
    const Profile *profile;
    void (*heartbeat)(void *); void *heartbeat_context;
} RenderTarget;
extern const Profile r_profiles[4];
extern const Scene scenes[];
extern const unsigned scene_count;
void r_camera(Camera *, const Scene *, int16_t yaw);
void r_prepare(DrawList *, const Scene *, const Camera *, const Profile *, unsigned first, unsigned step, unsigned limit);
void r_prepare_strided(DrawList *, const Scene *, const Camera *, const Profile *, unsigned first, unsigned step, unsigned limit, unsigned stride);
void r_sort(DrawList *);
void r_raster(const DrawList *, const RenderTarget *, RenderStats *);
int r_sprite(const RenderTarget *, const Texture *, int x, int y, int width, int height, RenderStats *);
uint8_t r_sample(const Texture *, int u, int v, const Profile *);
#endif
