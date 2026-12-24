#include "controller.h"

bool reef_check(ReefBench *b, const ReefBenchHal *hw) {
    hw->halt();
    b->allow_seek = false;
    b->checked = hw->configure(5);
    return b->checked;
}

static bool matches(const ReefMove *a, const ReefMove *b) {
    return (a->delta > 0) == (b->delta > 0) &&
        a->pps == b->pps && a->threshold == b->threshold;
}

static ReefStop measure(ReefBench *b, const ReefBenchHal *hw, const ReefMove *m) {
    const uint32_t start = hw->time_us();
    uint16_t next_valid = b->plan.plateau + REEF_MICROSTEPS;
    while (hw->active()) {
        if (hw->abort_pending()) return REEF_ABORT;
        if ((uint32_t)(hw->time_us() - start) >= b->plan.timeout_us) return REEF_TIME_LIMIT;
        if (b->used >= REEF_SAMPLE_MAX) return REEF_BUFFER_LIMIT;
        uint16_t first = hw->pulses();
        if (first < REEF_MICROSTEPS) { hw->idle(); continue; }

        uint16_t sg = 0;
        bool received = hw->read_sg(&sg);
        uint16_t last = hw->pulses();
        uint32_t elapsed = hw->time_us() - start;
        if (hw->abort_pending()) return REEF_ABORT;
        if (hw->timed_out() || elapsed >= b->plan.timeout_us) return REEF_TIME_LIMIT;
        if (!received) return REEF_DRIVER_FAULT;
        /* A reply spanning shutdown cannot be evidence of a good run. */
        if (!hw->active()) break;
        b->samples[b->used++] = (ReefSample){elapsed, first, last, sg};
        if (!sg || sg > 510U || (sg & 1U)) return REEF_ZERO_OR_INVALID;
        bool low = sg <= 2U * m->threshold;
        if (first >= b->plan.plateau + REEF_MICROSTEPS) {
            /* SG_RESULT updates once per full step. Repeated reads of one
               full step may stop a move but cannot unlock a search. */
            if (first >= next_valid) {
                ++b->valid;
                next_valid = first + REEF_MICROSTEPS;
            }
            if (sg < b->minimum) b->minimum = sg;
            if (low) return REEF_SG_LOW;
        } else if (m->seek && low) {
            return REEF_LOW_IN_RAMP;
        }
        hw->idle();
    }
    return REEF_PULSE_LIMIT;
}

ReefStop reef_run(ReefBench *b, const ReefBenchHal *hw, const ReefMove *m) {
    bool permission = b->allow_seek;
    b->allow_seek = false;
    b->used = b->valid = b->sent = 0;
    b->minimum = UINT16_MAX;
    b->plan.count = 0;
    hw->halt();
    if (!b->checked || !reef_plan_make(m, &b->plan) ||
        (m->seek && (!permission || !matches(&b->baseline, m)))) return REEF_BLOCKED;
    if (!hw->configure(m->threshold)) {
        b->checked = false;
        return REEF_CONFIG_FAULT;
    }
    if (hw->abort_pending()) return REEF_ABORT;
    if (!hw->start(b->plan.positive, b->plan.half_ticks, b->plan.count, b->plan.timeout_us)) {
        hw->halt();
        b->checked = false;
        return hw->abort_pending() ? REEF_ABORT : REEF_CONFIG_FAULT;
    }
    ReefStop stop = measure(b, hw, m);
    hw->halt(); /* First disable ENN, then read diagnostics or print. */
    b->sent = hw->pulses();
    if (hw->timed_out()) stop = REEF_TIME_LIMIT;
    if (!hw->healthy()) stop = REEF_DRIVER_FAULT;
    if (stop == REEF_PULSE_LIMIT && b->sent != b->plan.count) stop = REEF_DRIVER_FAULT;
    if (stop == REEF_DRIVER_FAULT) b->checked = false;
    if (stop == REEF_PULSE_LIMIT && hw->abort_pending()) stop = REEF_ABORT;
    if (!m->seek && m->pps <= REEF_LAST_SEEK_PPS &&
        stop == REEF_PULSE_LIMIT && b->valid >= 3U) {
        b->baseline = *m;
        b->allow_seek = true;
    }
    return stop;
}

const char *reef_reason(ReefStop stop) {
    static const char *const names[] = {
        "PULSE_LIMIT", "SG_LOW", "LOW_IN_RAMP", "ZERO_OR_INVALID",
        "TIME_LIMIT", "BUFFER_LIMIT", "ABORT", "DRIVER_OR_UART_FAULT",
        "BLOCKED", "CONFIG_FAULT"
    };
    return (unsigned)stop < sizeof(names)/sizeof(names[0]) ? names[stop] : "UNKNOWN";
}
