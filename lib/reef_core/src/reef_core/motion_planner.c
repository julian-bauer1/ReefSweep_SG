#include "motion_planner.h"

bool reef_move_valid(const ReefMove *m) {
    if (!m || !m->threshold || !m->delta ||
        m->delta < -REEF_PULSE_MAX || m->delta > REEF_PULSE_MAX) return false;
    switch (m->pps) {
        case 400: case 800: case 1200: case 1600: return true;
        case 2400: case 3200: return !m->seek;
        default: return false;
    }
}

bool reef_plan_make(const ReefMove *m, ReefPlan *p) {
    if (!p || !reef_move_valid(m)) return false;
    p->positive = m->delta > 0;
    p->count = (uint16_t)(p->positive ? m->delta : -m->delta);
    p->plateau = (uint16_t)((m->pps - 400U) / 200U * REEF_MICROSTEPS);
    uint32_t ticks = 0;
    for (unsigned i = 0; i < p->count; ++i) {
        unsigned ramp = 400U + 200U * (i / REEF_MICROSTEPS);
        unsigned rate = ramp < m->pps ? ramp : m->pps;
        p->half_ticks[i] = (uint16_t)(2500000U / rate);
        ticks += 2U * p->half_ticks[i];
    }
    p->timeout_us = ticks / 5U + 50000U;
    return true;
}
