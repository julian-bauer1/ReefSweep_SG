#pragma once
#include "reef_core/motion_planner.h"
#ifdef __cplusplus
extern "C" {
#endif
typedef enum { REEF_INVALID, REEF_HELP, REEF_CHECK, REEF_MOVE, REEF_SETTINGS, REEF_CURRENT, REEF_RAMP, REEF_CONFIRM } ReefCommand;
ReefCommand reef_cli_parse(const char *line, ReefMove *move, uint16_t *value);
#ifdef __cplusplus
}
#endif
