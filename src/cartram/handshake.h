#ifndef TOMBI_HANDSHAKE_H
#define TOMBI_HANDSHAKE_H
#include <stddef.h>
#include <stdint.h>
/* Wire words are 16-bit, native big endian on both target CPUs. Never publish
 * pointers, enums, size_t or library structs across the processor boundary.
 * Platform must supply ordered, cache-through access and serialize requests. */
typedef struct {
    uint16_t epoch, request, park[2], purge[2], state, error;
} tombi_mailbox;
typedef char tombi_mailbox_size[(sizeof(tombi_mailbox)==16)?1:-1];
typedef char tombi_mailbox_offsets[(offsetof(tombi_mailbox,purge)==8 &&
                                   offsetof(tombi_mailbox,error)==14)?1:-1];
#define TOMBI_IDLE 0u
#define TOMBI_PARK 1u
#define TOMBI_PURGE 2u
#define TOMBI_RUN 3u
#define TOMBI_HOLD 4u
/* This controller has no hardware access. Transfer callback must use public
 * md-cartram bus API, and is called only after both drain/park acknowledgements.
 * Worker ACK means DMA and cartridge reads finished, including the other CPU's
 * work queues. Purge ACK means that CPU has completed cache invalidation. */
typedef struct {
    volatile tombi_mailbox *mailbox;
    uint32_t started, timeout;
    void *ctx;
    int (*transfer)(void *);
} tombi_handshake;
int tombi_park_begin(tombi_handshake *, uint32_t now);
int tombi_park_poll(tombi_handshake *, uint32_t now);
int tombi_purge_begin(tombi_handshake *, uint32_t now);
int tombi_resume(tombi_handshake *, uint32_t now);
#endif
