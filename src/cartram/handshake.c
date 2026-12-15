#include "handshake.h"
/* HOLD is terminal until an external reset: neither timeout nor late ACKs
 * may call transfer or publish RUN. Unsigned elapsed handles timer wrap. */
static int hold(tombi_handshake *h, uint16_t error) {
    h->mailbox->error=error;h->mailbox->state=TOMBI_HOLD;
    h->mailbox->request=TOMBI_HOLD;return -1;
}
static int ready(tombi_handshake *h, uint32_t now, const volatile uint16_t ack[2]) {
    volatile tombi_mailbox *m=h->mailbox;
    if(m->state==TOMBI_HOLD)return -1;
    if((uint32_t)(now-h->started)>=h->timeout)return hold(h,1);
    return ack[0]==m->epoch && ack[1]==m->epoch;
}
int tombi_park_begin(tombi_handshake *h, uint32_t now) {
    volatile tombi_mailbox *m;
    if(!h || !h->mailbox || !h->timeout || h->timeout>0x7fffffffu || !h->transfer)return -1;
    m=h->mailbox;
    if(m->state!=TOMBI_IDLE && m->state!=TOMBI_RUN)return -1;
    /* Clear ACKs before reusing a bounded epoch, including wrap. */
    m->park[0]=m->park[1]=m->purge[0]=m->purge[1]=0;
    m->epoch=(uint16_t)(m->epoch+1u);if(!m->epoch)m->epoch=1;
    m->error=0;h->started=now;m->state=TOMBI_PARK;m->request=TOMBI_PARK;return 0;
}
int tombi_park_poll(tombi_handshake *h, uint32_t now) {
    int r;
    if(!h || !h->mailbox || h->mailbox->state!=TOMBI_PARK)return -1;
    r=ready(h,now,h->mailbox->park);
    /* Deliberately no implicit bus handoff: caller starts purge exactly once. */
    return r;
}
int tombi_purge_begin(tombi_handshake *h, uint32_t now) {
    int r=tombi_park_poll(h,now);
    if(r!=1)return r;
    if(!h->transfer(h->ctx))return hold(h,2);
    h->started=now;h->mailbox->state=TOMBI_PURGE;
    h->mailbox->request=TOMBI_PURGE;return 1;
}
int tombi_resume(tombi_handshake *h, uint32_t now) {
    int r;
    if(!h || !h->mailbox || h->mailbox->state!=TOMBI_PURGE)return -1;
    r=ready(h,now,h->mailbox->purge);
    if(r==1){h->mailbox->state=TOMBI_RUN;h->mailbox->request=TOMBI_RUN;}
    return r;
}
