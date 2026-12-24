#include <Arduino.h>
#include "reef/version.h"
#include "board/board_profile.h"
#include "platform/stepper_tmc2209.h"
#include "reef_app/controller.h"
#include "reef_app/cli.h"

namespace {
ReefBench bench = {};
char line[64];
size_t length = 0;
bool invalid = false, cr = false;

void help() {
    Serial.println(REEF_PROJECT_NAME " " REEF_FIRMWARE_VERSION " | D1 mini | outputs disabled");
    Serial.println("Dry bench only. No auto-home. Use LF. Send ONE line, then wait for READY.");
    Serial.println("check  |  free <signed_steps> <pps> <threshold>  |  seek <same format>");
    Serial.printf("TMC address %u, %u baud, target %u mA. Verify sense resistors.\n",
                  REEF_TMC_ADDRESS, REEF_TMC_UART_BAUD, REEF_TMC_RMS_MA);
}

void diagnostics() {
    const auto &r = reef_stepper_report();
    Serial.printf("stage=%s IOIN=0x%08lx DRV_STATUS=0x%08lx GSTAT=0x%02x\n",
                  r.stage, (unsigned long)r.ioin, (unsigned long)r.status, (unsigned)r.gstat);
}

void execute() {
    const auto *hw = reef_stepper_hal();
    ReefMove move = {};
    switch (invalid ? REEF_INVALID : reef_cli_parse(line, &move)) {
        case REEF_HELP: help(); break;
        case REEF_CHECK:
            Serial.println(reef_check(&bench, hw) ? "UART OK. Outputs disabled."
                                                  : "Check failed. Outputs disabled.");
            diagnostics();
            break;
        case REEF_MOVE: {
            const auto stop = reef_run(&bench, hw, &move);
            Serial.printf("stop=%s completed=%u limit=%u valid=%u free_min=%u next_seek=%s\n",
                reef_reason(stop), (unsigned)bench.sent, (unsigned)bench.plan.count,
                (unsigned)bench.valid, bench.valid ? (unsigned)bench.minimum : 0U,
                bench.allow_seek ? "allowed-once" : "blocked");
            if (stop == REEF_BLOCKED)
                Serial.println("Run check then free with same direction, pps and threshold.");
            else diagnostics();
            if (bench.used) Serial.println("time_us;step_before;step_after;SG_RESULT");
            for (unsigned i=0; i<bench.used; ++i) {
                const auto &s=bench.samples[i];
                Serial.printf("%lu;%u;%u;%u\n",(unsigned long)s.us,(unsigned)s.first,
                              (unsigned)s.last,(unsigned)s.sg);
                yield();
            }
            break;
        }
        default:
            bench.allow_seek = false;
            Serial.println("Invalid command. No motion. Type help.");
    }
    if (Serial.available()) {
        while (Serial.available()) Serial.read();
        bench.allow_seek = bench.checked = false;
        Serial.println("Buffered input discarded. Repeat check.");
    }
    Serial.println("READY");
}
}

void setup() {
    reef_stepper_init();
    Serial.begin(115200);
    Serial.println();
    help();
    Serial.println("READY");
}

void loop() {
    if (!Serial.available()) { delay(1); return; }
    const int c = Serial.read();
    if (c < 0) return;
    if (c == '\n') {
        line[length] = 0;
        if (length || invalid) execute();
        length=0;
        invalid=cr=false;
    } else if (c == '\r' && !cr) cr=true;
    else if (cr || length >= sizeof(line)-1 || (c < 32 && c != '\t') || c > 126) invalid=true;
    else line[length++] = (char)c;
}
