#ifndef TOMBI_P1B3_SCENE_H
#define TOMBI_P1B3_SCENE_H
#include "renderer.h"
/* Decode a verified TSC3 prefix. Texture pointers share prefix lifetime. */
int tombi_scene_decode(Scene *,Texture *,const uint8_t *,uint32_t prefix_bytes);
#endif
