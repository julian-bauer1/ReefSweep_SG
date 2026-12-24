#include <Arduino.h>
#include <SoftwareSerial.h>
#include <TMCStepper.h>
#include "board/board_profile.h"
#include "reef_core/motion_planner.h"
#include "stepper_tmc2209.h"

namespace {
constexpr uint32_t ENN = 1U << REEF_STEPPER_ENN_GPIO;
constexpr uint32_t STEP = 1U << REEF_STEPPER_STEP_GPIO;
SoftwareSerial bus(REEF_TMC_UART_RX_GPIO, REEF_TMC_UART_TX_GPIO);
TMC2209Stepper driver(&bus, REEF_TMC_RSENSE_OHM, REEF_TMC_ADDRESS);
ReefDriverReport report = {0, 0, 0, "boot"};

/* Only the timer touches STEP during a move. Its table is in static DRAM. */
const uint16_t *volatile table = nullptr;
volatile uint16_t sent = 0, cap = 0;
volatile bool running = false, high = false, expired = false;
volatile uint32_t started = 0, budget = 0;

void IRAM_ATTR pulse_isr() {
    if (!running) return;
    if ((uint32_t)(esp_get_cycle_count() - started) >= budget) {
        GPOS = ENN;
        GPOC = STEP;
        expired = true;
        running = false;
        return;
    }
    if (high) {
        GPOC = STEP;
        high = false;
        if (sent == cap) {
            GPOS = ENN;
            running = false;
        } else {
            timer1_write(table[sent - 1U]);
        }
    } else if (sent < cap) {
        GPOS = STEP;
        high = true;
        ++sent;  // Count actual rising edges, including an interrupted pulse.
        timer1_write(table[sent - 1U]);
    } else {
        GPOS = ENN;
        running = false;
    }
}

void halt() {
    const uint32_t state = xt_rsil(15);
    running = false;
    GPOS = ENN;
    GPOC = STEP;
    timer1_disable();
    xt_wsr_ps(state);
}

bool healthy() {
    report.stage = "DRV_STATUS";
    report.status = driver.DRV_STATUS();
    if (driver.CRCerror || !report.status || (report.status & 0x3fU)) return false;
    report.stage = "GSTAT";
    report.gstat = driver.GSTAT();
    if (driver.CRCerror || (report.gstat & 6U)) return false;
    report.stage = "OK";
    return true;
}

bool configure(uint8_t threshold, uint16_t current_ma) {
    halt();
    report = {0, 0, 0, "current"};
    if (current_ma < REEF_CURRENT_MIN || current_ma > REEF_CURRENT_MAX) return false;
    report.stage = "IOIN";
    report.ioin = driver.IOIN();
    if (driver.CRCerror || (report.ioin >> 24) != 0x21U) return false;
    report.stage = "ENN/STEP";
    if (!(report.ioin & 1U) || (report.ioin & 0x80U)) return false;
    report.stage = "IFCNT-before";
    const uint8_t before = driver.IFCNT();
    if (driver.CRCerror) return false;
    const uint16_t written = driver.bytesWritten;
    driver.begin();
    driver.pdn_disable(true);
    driver.I_scale_analog(false);
    driver.mstep_reg_select(true);
    driver.toff(4);
    driver.rms_current(current_ma);
    driver.microsteps(REEF_MICROSTEPS);
    driver.en_spreadCycle(false);
    driver.pwm_autoscale(true);
    driver.TPWMTHRS(0);
    driver.TCOOLTHRS(0xFFFFFU);
    driver.semin(0);
    driver.SGTHRS(threshold);
    driver.VACTUAL(0);  // STEP/DIR only, never automatic motion
    const uint16_t bytes = (uint16_t)(driver.bytesWritten - written);
    report.stage = "IFCNT-after";
    const uint8_t after = driver.IFCNT();
    if (driver.CRCerror || bytes != 17U * 8U || (uint8_t)(after - before) != 17U)
        return false;
    report.stage = "microsteps";
    if (driver.microsteps() != REEF_MICROSTEPS || driver.CRCerror) return false;
    return healthy();
}

bool abort_pending() { return Serial.available() > 0; }

bool start(bool positive, const uint16_t *ticks, uint16_t count, uint32_t timeout_us) {
    if (!ticks || !count || count > REEF_PROBE_MAX || !timeout_us ||
        timeout_us > 4250000U || abort_pending()) return false;
    digitalWrite(REEF_STEPPER_DIR_GPIO, positive ? HIGH : LOW);
    digitalWrite(REEF_STEPPER_ENN_GPIO, LOW);
    delay(5);
    if (abort_pending()) { halt(); return false; }
    const uint32_t state = xt_rsil(15);
    table = ticks;
    sent = 0;
    cap = count;
    high = expired = false;
    budget = timeout_us * (F_CPU / 1000000UL);
    started = esp_get_cycle_count();
    timer1_enable(TIM_DIV16, TIM_EDGE, TIM_SINGLE);
    running = true;
    timer1_write(50);
    xt_wsr_ps(state);
    return true;
}

bool read_sg(uint16_t *value) {
    *value = driver.SG_RESULT();
    return !driver.CRCerror;
}

const ReefBenchHal hal = {
    configure, start, halt, []() {return running;}, []() {return expired;},
    []() {return sent;}, read_sg, healthy, abort_pending,
    []() -> uint32_t {return micros();}, []() {yield();}
};
}

void reef_stepper_init() {
    digitalWrite(REEF_STEPPER_ENN_GPIO, HIGH);
    pinMode(REEF_STEPPER_ENN_GPIO, OUTPUT);
    digitalWrite(REEF_STEPPER_STEP_GPIO, LOW);
    pinMode(REEF_STEPPER_STEP_GPIO, OUTPUT);
    pinMode(REEF_STEPPER_DIR_GPIO, OUTPUT);
    timer1_isr_init();
    timer1_attachInterrupt(pulse_isr);
    halt();
    bus.begin(REEF_TMC_UART_BAUD);
    bus.enableIntTx(true);
}
const ReefBenchHal *reef_stepper_hal() { return &hal; }
const ReefDriverReport &reef_stepper_report() { return report; }
