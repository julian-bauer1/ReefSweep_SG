#include <Arduino.h>
#include <reef_uart.h>
#include "reef_cycle.h"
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

void settings() {
    Serial.printf("current=%u mA RMS requested; ramp=%u pps/fullstep; confirm=%u; outputs=disabled\n",
                  bench.current_ma, bench.ramp_increment, bench.confirmations);
    Serial.printf("checked=%s next_seek=%s\n", bench.checked ? "yes" : "no",
                  bench.allow_seek ? "allowed-once" : "blocked");
}

void help() {
    Serial.println(REEF_PROJECT_NAME " " REEF_FIRMWARE_VERSION " | D1 mini | outputs disabled");
    Serial.println("Dry bench only. No auto-home. Use LF. Send ONE line, then wait for READY.");
    Serial.println("check  |  free <signed_steps> <pps> <threshold>  |  seek <same format>");
    Serial.println("cycle 0..30 | supervised with scripts/cal107.sh only");
    Serial.println("probe <signed_steps> <800|1200|1600> <threshold> | supervised auto script only; check before each probe");
    Serial.println("settings | current <200..300, step 25> | ramp <100|200|300|400> | confirm <1|2>");
    Serial.println("Free <=800 pulses, seek <=240 pulses. Seek requires clean free with identical direction/pps/threshold/settings.");
    Serial.println("WARNING: startup has a bounded SG blanking zone. Verify clear path before each move.");
    Serial.printf("TMC address %u, %u baud. Verify sense resistors.\n",
                  REEF_TMC_ADDRESS, REEF_TMC_UART_BAUD);
    settings();
}

void diagnostics() {
    const auto &r = reef_stepper_report();
    Serial.printf("stage=%s IOIN=0x%08lx DRV_STATUS=0x%08lx GSTAT=0x%02x\n",
                  r.stage, (unsigned long)r.ioin, (unsigned long)r.status, (unsigned)r.gstat);
    if (r.start_ioin_valid)
        Serial.printf("start_IOIN=0x%08lx start_DIR=%u\n",
                      (unsigned long)r.start_ioin, (r.start_ioin & 0x200U) ? 1U : 0U);
}

bool acknowledge(unsigned run,bool hold){
    Serial.printf("NEXT %u\n",run);
    char expected[16];
    snprintf(expected,sizeof expected,"ACK %u\n",run);
    uint32_t t=millis();
    for(const char *p=expected;*p;p++){
        while(!Serial.available()){
            if(millis()-t>2500 || (hold && !reef_holding()))return false;
            delay(1);
        }
        if(Serial.read()!=*p) return false;
    }
    return (!hold || reef_holding()) && !Serial.available();
}

void autocal(unsigned blocks){
    const auto *hw=reef_stepper_hal();
    ReefCycle cycle(blocks,micros());
    hw->halt();
    for(unsigned i=0;i<800;i++){
        const auto move=cycle.next();
        bool resume=i!=0;
        const char *phase=cycle.name();
        unsigned guard=cycle.guard();
        bool fixed=cycle.fixed();
        ReefStop reason=REEF_CONFIG_FAULT;
        reefStats={};
        bool success=reef_cal_move(bench,move,resume,reason,fixed,guard);
        if(!success)hw->halt();
        const char *fault=success?cycle.record(bench,reason):"DRIVE";
        if(!fault && (reefStats.timeouts || reefStats.bad))fault="UART_RETRY";
        bool keep=!fault && cycle.phase!=ReefCycle::DONE;
        if(!keep)hw->halt();
        Serial.printf("RUN %u phase=%s delta=%d pps=%u hold=%u t=%u stop=%s sent=%u n=%u timeout=%u bad=%u zero=%u guard=%u active=%u fixed=%u\n",
            i,phase,int(move.delta),move.pps,unsigned(resume),move.threshold,reef_reason(reason),bench.sent,
            bench.used,reefStats.timeouts,reefStats.bad,reefStats.validZero,guard,unsigned(bench.guard_active),unsigned(fixed));
        for(unsigned j=0;j<bench.used;j++){
            const auto &p=bench.samples[j];
            Serial.printf("%u;%lu;%u;%u;%u;%u\n",i,(unsigned long)p.us,p.first,p.last,p.sg,p.settled);
            yield();
        }
        if(bench.terminal_sample_present){
            const auto &p=bench.terminal_sample;
            Serial.printf("CUTOFF us=%lu first=%u last=%u sg=%u\n",(unsigned long)p.us,p.first,p.last,p.sg);
        }
        diagnostics();
        if(fault){ Serial.printf("FAIL %s\n",fault); break; }
        Serial.printf("DATA block=%u pos_est=%d err=%d hits=%u tries=%u next=%s\n",
            cycle.completed,cycle.position,cycle.error,cycle.streak,cycle.attempts,cycle.name());
        if(!keep){
            auto &p=cycle.cal.best;
            Serial.printf("BENCH_DONE neg=%u pos=%u sg_neg=%u sg_pos=%u blocks=%u runs=%u\n",
                p.s[0].center,p.s[1].center,p.s[0].t,p.s[1].t,cycle.completed,i+1);
            break;
        }
        if(!acknowledge(i,keep)){hw->halt(); Serial.println("FAIL ACK_OR_HOLD");break;}
    }
    hw->halt();
    reef_init(&bench);
    Serial.println("READY");
}
void execute() {
    if(!invalid && bench.checked && !Serial.available() && !strncmp(line,"cycle ",6)){
        for(unsigned n=0;n<=30;n++){
            char cmd[16];
            snprintf(cmd,sizeof cmd,"cycle %u",n);
            if(!strcmp(line,cmd)){autocal(n);return;}
        }
    }
    const auto *hw = reef_stepper_hal();
    ReefMove move = {};
    uint16_t value = 0;
    switch (invalid ? REEF_INVALID : reef_cli_parse(line, &move, &value)) {
        case REEF_HELP: help(); break;
        case REEF_SETTINGS: settings(); break;
        case REEF_CURRENT:
        case REEF_RAMP:
        case REEF_CONFIRM: {
            ReefCommand cmd = reef_cli_parse(line, &move, &value);
            hw->halt();
            bool ok = cmd == REEF_CURRENT ? reef_set_current(&bench, value) :
                      cmd == REEF_RAMP ? reef_set_ramp(&bench, value) :
                      reef_set_confirmations(&bench, value);
            Serial.println(ok ? "Setting changed. Repeat check." : "Invalid setting.");
            settings();
            break;
        }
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
            if (stop != REEF_BLOCKED) {
                Serial.printf("motion_delta=%d pps=%u samples=%u\n", (int)move.delta, (unsigned)move.pps, (unsigned)bench.used);
                Serial.printf("gate=%u startup_samples=%u startup_zero=%u current_ma=%u ramp=%u confirm=%u threshold=%u baseline_min=%u\n",
                    bench.plan.plateau + REEF_MICROSTEPS, bench.startup_samples, bench.startup_zero,
                    bench.current_ma, bench.ramp_increment, bench.confirmations, move.threshold,
                    bench.allow_seek || move.seek ? bench.baseline_min : 0U);
                Serial.printf("first_low_us=%lu first_low_step=%u decision_us=%lu decision_step=%u disabled_us=%lu extra_after_decision=%u\n",
                    (unsigned long)bench.first_low_us, bench.first_low_step,
                    (unsigned long)bench.decision_us, bench.decision_step,
                    (unsigned long)bench.disabled_us,
                    bench.decision_step && bench.sent >= bench.decision_step ? bench.sent - bench.decision_step : 0U);
            }
            if (stop == REEF_BLOCKED)
                Serial.println("No movement. Repeat check then clean free with same direction/pps/threshold; verify clear startup path and seek length.");
            else diagnostics();
            if (bench.terminal_sample_present) {
                const auto &s=bench.terminal_sample;
                Serial.printf("terminal_sample_us=%lu terminal_first=%u terminal_last=%u terminal_sg=%u terminal_valid_range=%u diagnostic_only=1\n",
                    (unsigned long)s.us,(unsigned)s.first,(unsigned)s.last,(unsigned)s.sg,
                    (s.sg <= 510U && !(s.sg & 1U)) ? 1U : 0U);
            }
            if (bench.used) Serial.println("time_us;step_before;step_after;SG_RESULT;phase");
            for (unsigned i=0; i<bench.used; ++i) {
                const auto &s=bench.samples[i];
                Serial.printf("%lu;%u;%u;%u;%s\n",(unsigned long)s.us,(unsigned)s.first,
                              (unsigned)s.last,(unsigned)s.sg,s.settled ? "RUN" : "START");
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
    reef_init(&bench);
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
