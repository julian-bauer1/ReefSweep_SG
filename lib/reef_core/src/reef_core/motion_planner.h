#pragma once
#include <stdbool.h>
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif

enum { REEF_PULSE_MAX = 800, REEF_MICROSTEPS = 16, REEF_LAST_SEEK_PPS = 1600 };
typedef struct {
    int16_t delta;
    uint16_t pps;
    uint8_t threshold;
    bool seek;
} ReefMove;

typedef struct {
    uint16_t half_ticks[REEF_PULSE_MAX];  /* Timer1 / 16 = 5 MHz */
    uint16_t count, plateau;
    uint32_t timeout_us;
    bool positive;
} ReefPlan;

bool reef_move_valid(const ReefMove *move);
bool reef_plan_make(const ReefMove *move, ReefPlan *plan);
#ifdef __cplusplus
}
#endif
