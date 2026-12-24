#include "controller.h"
#include <string.h>

void reef_init(ReefBench *b) {
    memset(b, 0, sizeof(*b));
    b->current_ma = REEF_CURRENT_MAX;
    b->ramp_increment = REEF_RAMP_DEFAULT;
    b->confirmations = 1;
}

static void invalidate(ReefBench *b) {
    b->checked = b->allow_seek = false;
}

bool reef_set_current(ReefBench *b, uint16_t ma) {
    if (ma < REEF_CURRENT_MIN || ma > REEF_CURRENT_MAX || ma % 25) return false;
    b->current_ma = ma;
    invalidate(b);
    return true;
}
bool reef_set_ramp(ReefBench *b, uint16_t increment) {
    if (increment < 100 || increment > 400 || increment % 100) return false;
    b->ramp_increment = increment;
    invalidate(b);
    return true;
}
bool reef_set_confirmations(ReefBench *b, uint16_t n) {
    if (n != 1 && n != 2) return false;
    b->confirmations = (uint8_t)n;
    invalidate(b);
    return true;
}

bool reef_check(ReefBench *b, const ReefBenchHal *hw) {
    hw->halt();
    b->allow_seek = false;
    b->checked = hw->configure(5, b->current_ma);
    return b->checked;
}

static bool matches(const ReefMove *a, const ReefMove *b) {
    return (a->delta > 0) == (b->delta > 0) &&
        a->pps == b->pps && a->threshold == b->threshold;
}

ReefStop reef_measure(ReefBench *b, const ReefBenchHal *hw, const ReefMove *m, uint32_t start) {
    uint16_t gate = b->plan.plateau + REEF_MICROSTEPS;
    uint16_t next_valid = gate;
    uint16_t next_low = 0;
    while (hw->active()) {
        if (hw->abort_pending()) return REEF_ABORT;
        if ((uint32_t)(hw->time_us() - start) >= b->plan.timeout_us) return REEF_TIME_LIMIT;
        if (b->used >= REEF_SAMPLE_MAX) return REEF_BUFFER_LIMIT;
        uint16_t first = hw->pulses();
        if (first < REEF_MICROSTEPS) { hw->idle(); continue; }

        uint16_t sg = 0;
        bool received = hw->read_sg(&sg);
        /* Cal mode: prevent an ISR rising edge between the terminal count
           and halt. Keep cap, time limit and UART fault precedence. */
        if (b->guard_from && first>=b->guard_from && b->valid>=50 && b->minimum>=36) b->guard_active=true;
        const unsigned trip = b->guard_active ? 28U : 2U*m->threshold;
        const bool latch = b->freeze_step && received && first>=gate &&
            b->confirmations==1 && sg<=trip && !(sg&1U);
        uint16_t last = latch ? b->freeze_step() : hw->pulses();
        uint32_t elapsed = hw->time_us() - start;
        if (hw->abort_pending()) return REEF_ABORT;
        if (hw->timed_out() || elapsed >= b->plan.timeout_us) return REEF_TIME_LIMIT;
        if (!received) return REEF_DRIVER_FAULT;
        /* A reply spanning the hard pulse cutoff is not valid evidence
           of contact. Keep it as diagnostic data only. */
        if (!hw->active()) {
            b->terminal_sample = (ReefSample){elapsed, first, last, sg, first >= gate};
            b->terminal_sample_present = true;
            break;
        }
        bool settled = first >= gate;
        b->samples[b->used++] = (ReefSample){elapsed, first, last, sg, settled};
        if (sg > 510U || (sg & 1U)) return REEF_INVALID_SG;
        if (!settled) {
            /* Bounded, explicitly assumed mechanically clear acceleration.
               A CRC-valid zero is possible at startup. Never ignore bus faults. */
            ++b->startup_samples;
            if (!sg) ++b->startup_zero;
            hw->idle();
            continue;
        }

        if (first >= next_valid) {
            ++b->valid;
            next_valid = first + REEF_MICROSTEPS;
        }
        if (sg < b->minimum) b->minimum = sg;
        bool low = sg <= trip;
        /* A CRC-valid zero in settled motion is an immediate protective stop,
           distinct from a confirmed nonzero threshold crossing. */
        if (!sg) {
            if (!b->low_count) { b->first_low_step = last; b->first_low_us = elapsed; }
            b->decision_step = last; b->decision_us = elapsed;
            return REEF_SG_ZERO;
        }
        if (low) {
            if (!b->low_count) {
                b->first_low_step = last;
                b->first_low_us = elapsed;
                b->low_count = 1;
                /* Conservative: next read begins one full step AFTER this reply. */
                next_low = last + REEF_MICROSTEPS;
            } else if (first >= next_low) {
                ++b->low_count;
                next_low = last + REEF_MICROSTEPS;
            }
            if (b->low_count >= b->confirmations) {
                b->decision_step = last;
                b->decision_us = elapsed;
                return REEF_SG_LOW;
            }
        } else {
            b->low_count = 0;  /* No accumulated nonconsecutive threshold votes. */
            b->first_low_step = 0;
            b->first_low_us = 0;
        }
        hw->idle();
    }
    return REEF_PULSE_LIMIT;
}

ReefStop reef_run(ReefBench *b, const ReefBenchHal *hw, const ReefMove *m) {
    bool permission = b->allow_seek;
    b->allow_seek = false;
    b->used = b->valid = b->sent = b->startup_samples = b->startup_zero = 0;
    b->terminal_sample_present = false;
    b->low_count = 0;
    b->first_low_step = b->decision_step = 0;
    b->first_low_us = b->decision_us = b->disabled_us = 0;
    b->minimum = UINT16_MAX;
    b->plan.count = 0;
    hw->halt();
    if (!b->checked || !reef_plan_make(m, &b->plan, b->ramp_increment) ||
        (m->seek && (!permission || !matches(&b->baseline, m)))) return REEF_BLOCKED;
    if (!hw->configure(m->threshold, b->current_ma)) {
        invalidate(b);
        return REEF_CONFIG_FAULT;
    }
    if (hw->abort_pending()) return REEF_ABORT;
    if (!hw->start(b->plan.positive, b->plan.half_ticks, b->plan.count, b->plan.timeout_us)) {
        hw->halt();
        invalidate(b);
        return hw->abort_pending() ? REEF_ABORT : REEF_CONFIG_FAULT;
    }
    const uint32_t start = hw->time_us();
    ReefStop stop = reef_measure(b, hw, m, start);
    hw->halt(); /* Disable ENN BEFORE diagnostics, printing or another command. */
    b->disabled_us = hw->time_us() - start;
    b->sent = hw->pulses();
    if (hw->timed_out()) stop = REEF_TIME_LIMIT;
    if (!hw->healthy()) stop = REEF_DRIVER_FAULT;
    if (stop == REEF_PULSE_LIMIT && b->sent != b->plan.count) stop = REEF_DRIVER_FAULT;
    if (stop == REEF_PULSE_LIMIT && hw->abort_pending()) stop = REEF_ABORT;
    if (stop == REEF_DRIVER_FAULT || stop == REEF_INVALID_SG || stop == REEF_TIME_LIMIT ||
        stop == REEF_BUFFER_LIMIT || stop == REEF_ABORT) invalidate(b);
    if (m->probe) invalidate(b); /* Dedicated one-shot check before every extended probe. */
    if (!m->seek && !m->probe && m->pps <= REEF_LAST_SEEK_PPS &&
        stop == REEF_PULSE_LIMIT && b->valid >= 3U && !b->low_count &&
        b->minimum >= 2U * m->threshold + REEF_BASELINE_MARGIN) {
        b->baseline = *m;
        b->baseline_min = b->minimum;
        b->allow_seek = true;
    }
    return stop;
}

const char *reef_reason(ReefStop stop) {
    static const char *const names[] = {
        "PULSE_LIMIT", "SG_LOW", "SG_ZERO", "INVALID_SG",
        "TIME_LIMIT", "BUFFER_LIMIT", "ABORT", "DRIVER_OR_UART_FAULT",
        "BLOCKED", "CONFIG_FAULT"
    };
    return (unsigned)stop < sizeof(names)/sizeof(names[0]) ? names[stop] : "UNKNOWN";
}
