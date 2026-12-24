#include "motion_planner.h"

bool reef_move_valid(const ReefMove *m) {
    if (!m || !m->threshold || !m->delta || (m->probe && m->seek)) return false;
    int max = m->probe ? REEF_PROBE_MAX : REEF_PULSE_MAX;
    if (m->delta < -max || m->delta > max) return false;
    if (m->probe && !(m->pps==3200 && (m->delta==3200 || m->delta==-3200) && m->threshold==42) && (m->pps != 800 && m->pps != 1200 && m->pps != 1600)) return false;
    if (m->seek && (m->delta < -REEF_SEEK_MAX || m->delta > REEF_SEEK_MAX)) return false;
    switch (m->pps) {
        case 400: case 800: case 1200: case 1600: return true;
        case 2400: case 3200: return !m->seek;
        default: return false;
    }
}

bool reef_plan_make(const ReefMove *m, ReefPlan *p, uint16_t ramp_increment) {
    if (!p || !reef_move_valid(m) || ramp_increment < 100 || ramp_increment > 400 || ramp_increment % 100) return false;
    p->positive = m->delta > 0;
    p->count = (uint16_t)(p->positive ? m->delta : -m->delta);
    p->plateau = (uint16_t)(((m->pps - 400U + ramp_increment - 1U) / ramp_increment) * REEF_MICROSTEPS);
    /* A seek must leave room for settled measurements after startup.
       Prefix is explicitly assumed mechanically clear by operator. */
    if ((m->seek || m->probe) && p->count < p->plateau + 2U * REEF_MICROSTEPS) return false;
    uint32_t ticks = 0;
    for (unsigned i = 0; i < p->count; ++i) {
        unsigned ramp = 400U + ramp_increment * (i / REEF_MICROSTEPS);
        unsigned rate = ramp < m->pps ? ramp : m->pps;
        p->half_ticks[i] = (uint16_t)(2500000U / rate);
        ticks += 2U * p->half_ticks[i];
    }
    p->timeout_us = ticks / 5U + 50000U;
    return true;
}
