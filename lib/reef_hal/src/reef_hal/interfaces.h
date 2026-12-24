#pragma once
#include <stdbool.h>
#include <stdint.h>

/* All callbacks are synchronous. start() borrows the tick table until halt().
 * The ISR must enforce count and timeout even while read_sg() is blocked. */
typedef struct {
    bool (*configure)(uint8_t threshold, uint16_t current_ma);
    bool (*start)(bool positive, const uint16_t *ticks, uint16_t count, uint32_t timeout_us);
    void (*halt)(void);
    bool (*active)(void);
    bool (*timed_out)(void);
    uint16_t (*pulses)(void);
    bool (*read_sg)(uint16_t *sg);
    bool (*healthy)(void);
    bool (*abort_pending)(void);
    uint32_t (*time_us)(void);
    void (*idle)(void);
} ReefBenchHal;
