#pragma once
#include "reef_core/motion_planner.h"
#ifdef __cplusplus
extern "C" {
#endif
typedef enum { REEF_INVALID, REEF_HELP, REEF_CHECK, REEF_MOVE } ReefCommand;
ReefCommand reef_cli_parse(const char *line, ReefMove *move);
#ifdef __cplusplus
}
#endif
