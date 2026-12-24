#pragma once
#include <stdbool.h>
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif

enum { REEF_PULSE_MAX = 800, REEF_PROBE_MAX = 3200, REEF_SEEK_MAX = 240, REEF_MICROSTEPS = 16, REEF_LAST_SEEK_PPS = 1600, REEF_CURRENT_MIN = 200, REEF_CURRENT_MAX = 300, REEF_RAMP_DEFAULT = 200 };
typedef struct {
    int16_t delta;
    uint16_t pps;
    uint8_t threshold;
    bool seek;
    bool probe;
} ReefMove;

typedef struct {
    uint16_t half_ticks[REEF_PROBE_MAX];  /* Timer1 / 16 = 5 MHz */
    uint16_t count, plateau;
    uint32_t timeout_us;
    bool positive;
} ReefPlan;

bool reef_move_valid(const ReefMove *move);
bool reef_plan_make(const ReefMove *move, ReefPlan *plan, uint16_t ramp_increment);
#ifdef __cplusplus
}
#endif
