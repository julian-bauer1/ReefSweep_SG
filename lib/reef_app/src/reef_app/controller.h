#pragma once
#include "reef_hal/interfaces.h"
#include "reef_core/motion_planner.h"
#ifdef __cplusplus
extern "C" {
#endif

enum { REEF_SAMPLE_MAX = 320 };
typedef enum {
    REEF_PULSE_LIMIT, REEF_SG_LOW, REEF_LOW_IN_RAMP, REEF_ZERO_OR_INVALID,
    REEF_TIME_LIMIT, REEF_BUFFER_LIMIT, REEF_ABORT, REEF_DRIVER_FAULT,
    REEF_BLOCKED, REEF_CONFIG_FAULT
} ReefStop;

typedef struct {
    uint32_t us;
    uint16_t first, last, sg;
} ReefSample;

typedef struct {
    ReefPlan plan;
    ReefSample samples[REEF_SAMPLE_MAX];
    uint16_t used, valid, minimum, sent;
    bool checked, allow_seek;
    ReefMove baseline;
} ReefBench;

bool reef_check(ReefBench *b, const ReefBenchHal *hw);
ReefStop reef_run(ReefBench *b, const ReefBenchHal *hw, const ReefMove *m);
const char *reef_reason(ReefStop stop);
#ifdef __cplusplus
}
#endif
