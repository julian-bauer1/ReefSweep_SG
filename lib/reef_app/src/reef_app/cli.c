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

ReefCommand reef_cli_parse(const char *line, ReefMove *out, uint16_t *value) {
    if (!line || !out || !value) return REEF_INVALID;
    const char *p = spaces(line);
    if (!strncmp(p, "check", 5) && !*spaces(p+5)) return REEF_CHECK;
    if (!strncmp(p, "help", 4) && !*spaces(p+4)) return REEF_HELP;
    if (!strncmp(p, "settings", 8) && !*spaces(p+8)) return REEF_SETTINGS;
    struct { const char *name; ReefCommand cmd; unsigned min, max, step; } settings[] = {
        {"current", REEF_CURRENT, REEF_CURRENT_MIN, REEF_CURRENT_MAX, 25},
        {"ramp", REEF_RAMP, 100, 400, 100},
        {"confirm", REEF_CONFIRM, 1, 2, 1}
    };
    for (unsigned i = 0; i < sizeof(settings)/sizeof(*settings); ++i) {
        size_t len = strlen(settings[i].name);
        if (!strncmp(p, settings[i].name, len)) {
            p += len;
            int x;
            if (!number(&p, false, settings[i].max, &x) || *spaces(p) ||
                x < (int)settings[i].min || x % (int)settings[i].step) return REEF_INVALID;
            *value = (uint16_t)x;
            return settings[i].cmd;
        }
    }
    bool seek = !strncmp(p, "seek", 4);
    bool probe = !strncmp(p, "probe", 5);
    if (!seek && !probe && strncmp(p, "free", 4)) return REEF_INVALID;
    p += probe ? 5 : 4;
    int delta, rate, threshold;
    if (!number(&p, true, probe ? REEF_PROBE_MAX : REEF_PULSE_MAX, &delta) ||
        !number(&p, false, 3200, &rate) ||
        !number(&p, false, 255, &threshold) || *spaces(p)) return REEF_INVALID;
    ReefMove move = {(int16_t)delta, (uint16_t)rate, (uint8_t)threshold, seek, probe};
    if (!reef_move_valid(&move)) return REEF_INVALID;
    *out = move;
    return REEF_MOVE;
}
