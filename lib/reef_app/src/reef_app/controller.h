#pragma once
#include "reef_hal/interfaces.h"
#include "reef_core/motion_planner.h"
#ifdef __cplusplus
extern "C" {
#endif

enum { REEF_SAMPLE_MAX = 640, REEF_BASELINE_MARGIN = 8 };
typedef enum {
    REEF_PULSE_LIMIT, REEF_SG_LOW, REEF_SG_ZERO, REEF_INVALID_SG,
    REEF_TIME_LIMIT, REEF_BUFFER_LIMIT, REEF_ABORT, REEF_DRIVER_FAULT,
    REEF_BLOCKED, REEF_CONFIG_FAULT
} ReefStop;

typedef struct {
    uint32_t us;
    uint16_t first, last, sg;
    bool settled;
} ReefSample;
typedef struct {
    uint16_t (*freeze_step)(void); /* optional atomic edge inhibit + count */
    ReefPlan plan;
    ReefSample samples[REEF_SAMPLE_MAX];
    ReefSample terminal_sample;
    bool terminal_sample_present;
    uint16_t guard_from;
    bool guard_active;
    uint16_t used, valid, minimum, sent;
    uint16_t current_ma, ramp_increment;
    uint8_t confirmations, low_count;
    uint16_t first_low_step, decision_step;
    uint32_t first_low_us, decision_us, disabled_us;
    uint16_t startup_samples, startup_zero;
    bool checked, allow_seek;
    ReefMove baseline;
    uint16_t baseline_min;
} ReefBench;

void reef_init(ReefBench *b);
bool reef_set_current(ReefBench *b, uint16_t ma);
bool reef_set_ramp(ReefBench *b, uint16_t increment);
bool reef_set_confirmations(ReefBench *b, uint16_t n);
bool reef_check(ReefBench *b, const ReefBenchHal *hw);
ReefStop reef_measure(ReefBench *b, const ReefBenchHal *hw, const ReefMove *m, uint32_t start);
ReefStop reef_run(ReefBench *b, const ReefBenchHal *hw, const ReefMove *m);
const char *reef_reason(ReefStop stop);
#ifdef __cplusplus
}
#endif
