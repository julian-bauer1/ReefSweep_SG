#pragma once
#include "reef_hal/interfaces.h"
struct ReefDriverReport {
    uint32_t ioin, status;
    uint8_t gstat;
    const char *stage;
};
void reef_stepper_init();
const ReefBenchHal *reef_stepper_hal();
const ReefDriverReport &reef_stepper_report();
