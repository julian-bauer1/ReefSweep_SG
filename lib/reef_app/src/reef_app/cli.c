#include "cli.h"
#include <string.h>

static const char *spaces(const char *p) {
    while (*p == ' ' || *p == '\t') ++p;
    return p;
}

/* Require token boundaries. Never truncate a large integer into a valid move. */
static bool number(const char **cursor, bool sign, unsigned max, int *out) {
    const char *p = spaces(*cursor);
    if (p == *cursor) return false;
    bool negative = sign && *p == '-';
    if (negative || (sign && *p == '+')) ++p;
    if (*p < '0' || *p > '9') return false;
    unsigned value = 0;
    do {
        value = value * 10U + (unsigned)(*p++ - '0');
        if (value > max) return false;
    } while (*p >= '0' && *p <= '9');
    *out = negative ? -(int)value : (int)value;
    *cursor = p;
    return true;
}

ReefCommand reef_cli_parse(const char *line, ReefMove *out) {
    if (!line || !out) return REEF_INVALID;
    const char *p = spaces(line);
    if (!strncmp(p, "check", 5) && !*spaces(p+5)) return REEF_CHECK;
    if (!strncmp(p, "help", 4) && !*spaces(p+4)) return REEF_HELP;
    bool seek = !strncmp(p, "seek", 4);
    if (!seek && strncmp(p, "free", 4)) return REEF_INVALID;
    p += 4;
    int delta, rate, threshold;
    if (!number(&p, true, REEF_PULSE_MAX, &delta) ||
        !number(&p, false, 3200, &rate) ||
        !number(&p, false, 255, &threshold) || *spaces(p)) return REEF_INVALID;
    ReefMove move = {(int16_t)delta, (uint16_t)rate, (uint8_t)threshold, seek};
    if (!reef_move_valid(&move)) return REEF_INVALID;
    *out = move;
    return REEF_MOVE;
}
