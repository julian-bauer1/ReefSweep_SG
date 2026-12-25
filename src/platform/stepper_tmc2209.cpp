#include <reef_uart.h>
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
ReefDriverReport report = {0, 0, 0, "boot", 0, false};

/* Only the timer touches STEP during a move. Its table is in static DRAM. */
const uint16_t *volatile table = nullptr;
volatile uint16_t sent = 0, cap = 0;
volatile bool holding=false, fixedTarget=false;
volatile bool inhibit=false;
uint16_t freeze_step(){
    const uint32_t state=xt_rsil(15);
    inhibit=true;
    const uint16_t count=sent;
    xt_wsr_ps(state);
    return count;
}
volatile bool running = false, high = false, expired = false;
volatile uint32_t started = 0, budget = 0;

// Hold watchdog. ENN goes HIGH only after the full hold time has really passed.
// The core disables the timer1 edge interrupt before it calls a single-shot ISR,
// so an early interrupt must RE-ARM the remaining time, not just return.
volatile uint32_t holdStart=0, holdCycles=0, holdShift=0;
volatile uint32_t earlyIrq=0, earlyUs=0;
volatile bool holdExpired=false;
static_assert(F_CPU==80000000UL,"hold watchdog assumes CPU cycles == timer APB cycles");
static const uint32_t HOLD_SLACK=F_CPU/1000; // 1 ms

static inline __attribute__((always_inline)) void arm_hold(uint32_t ticks,uint32_t shift){
    holdShift=shift;            // timer divider as a power of two
    holdCycles=ticks<<shift;
    holdExpired=false;
    holdStart=esp_get_cycle_count();
    holding=true;
    timer1_write(ticks);
}

void IRAM_ATTR pulse_isr() {
    if (holding) {
        const uint32_t elapsed=esp_get_cycle_count()-holdStart;
        if (elapsed+HOLD_SLACK < holdCycles) { // stale step interrupt
            ++earlyIrq;
            earlyUs=elapsed/(F_CPU/1000000UL);
            timer1_write((holdCycles-elapsed)>>holdShift);
            return;
        }
        GPOS=ENN;
        holding=false;
        holdExpired=true;
        return;
    }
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
            if (fixedTarget) {
                arm_hold(500000,4); // TIM_DIV16: 100 ms to transfer to the hold watchdog
            } else GPOS = ENN;
            running = false;
        } else {
            timer1_write(table[sent - 1U]);
        }
    } else if (inhibit) {
        timer1_write(5000); // keep timeout guard, never raise STEP here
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
    holding = false;
    running = false;
    GPOS = ENN;
    GPOC = STEP;
    timer1_disable();
    xt_wsr_ps(state);
}

const char *faultName=nullptr;
bool fail(const char *why){ if(!faultName) faultName=why; return false; } // first cause wins

bool healthy() {
    report.stage = "DRV_STATUS";
    report.status = driver.DRV_STATUS();
    if (driver.CRCerror || !report.status || (report.status & 0x3fU)) return false;
    report.stage = "GSTAT";
    report.gstat = driver.GSTAT();
    if (driver.CRCerror || (report.gstat & 7U)) return false;
    report.stage = "OK";
    return true;
}

bool configure(uint8_t threshold, uint16_t current_ma) {
    halt();
    report = {0, 0, 0, "current", 0, false};
    if (current_ma < REEF_CURRENT_MIN || current_ma > REEF_CURRENT_MAX) return false;
    report.stage = "IOIN";
    report.ioin = driver.IOIN();
    if (driver.CRCerror || (report.ioin >> 24) != 0x21U) return false;
    report.stage = "ENN/STEP";
    if (!(report.ioin & 1U) || (report.ioin & 0x80U)) return false;
    // A power-on reset flag may be present before initialization.
    // Never clear a driver fault. Establish an explicitly clear reset
    // baseline *before* writing the motion configuration, then reject
    // any reset occurring during configuration or motion.
    report.stage = "GSTAT-before";
    report.gstat = driver.GSTAT();
    if (driver.CRCerror || (report.gstat & 6U)) return false;
    if (report.gstat & 1U) {
        report.stage = "GSTAT-clear-IFCNT";
        const uint8_t clear_before = driver.IFCNT();
        if (driver.CRCerror) return false;
        // TMCStepper 0.7.3 GSTAT(uint8_t) writes 0b111 regardless of
        // argument. We only call it after checking that fault bits are 0.
        driver.GSTAT(1);
        const uint8_t clear_after = driver.IFCNT();
        if (driver.CRCerror || (uint8_t)(clear_after-clear_before) != 1U) return false;
        report.stage = "GSTAT-clear-verify";
        report.gstat = driver.GSTAT();
        if (driver.CRCerror || (report.gstat & 7U)) return false;
    }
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

bool start_mode(bool positive, const uint16_t *ticks, uint16_t count, uint32_t timeout_us, bool resume,bool fixed=false,bool fullWait=false) {
    if (!ticks || !count || count > REEF_PROBE_MAX || !timeout_us ||
        timeout_us > 4250000U) return fail("start-args");
    if (abort_pending()) return fail("serial-abort");
    digitalWrite(REEF_STEPPER_DIR_GPIO, positive ? HIGH : LOW);
    if (resume!=holding) return fail(holdExpired ? "hold-watchdog-expired" : "start-hold-state");
    // Verify actual pin state at the driver against expected ENN.
    // IOIN bit 9: DIR, bit 7: STEP, bit 0: ENN.
    report.stage = "DIR-verify";
    report.start_ioin = driver.IOIN();
    report.start_ioin_valid = !driver.CRCerror && (report.start_ioin >> 24)==0x21U;
    if (!report.start_ioin_valid || bool(report.start_ioin & 1U)==resume ||
        (report.start_ioin & 0x80U) || ((report.start_ioin & 0x200U)!=0) != positive)
        return fail("start-dir-verify");
    report.stage = "GSTAT-prestart";
    report.gstat = driver.GSTAT();
    if (driver.CRCerror || (report.gstat & 7U)) return fail("start-gstat");
    if (abort_pending()) return fail("serial-abort");
    if (!resume) digitalWrite(REEF_STEPPER_ENN_GPIO, LOW);
    delay(resume && !fullWait ? 5 : 150); // StealthChop: standstill with current before the first step
    if (abort_pending()) { halt(); return fail("serial-abort"); }
    const uint32_t state = xt_rsil(15);
    if (resume && !holding) { xt_wsr_ps(state); return fail("hold-watchdog-expired"); }
    timer1_disable();
    holding=false;
    table = ticks;
    sent = 0;
    cap = count;
    fixedTarget=fixed;
    inhibit = false;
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

bool start(bool pos,const uint16_t *ticks,uint16_t count,uint32_t us){return start_mode(pos,ticks,count,us,false);}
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

bool reef_holding(){ return holding; }

// No ENN edge on a successful reversal. Independent timer also bounds UART stalls.
static bool hold_end(bool fixed, bool keepCurrent=false) {
    const uint32_t state=xt_rsil(15);
    if (expired || (fixed ? (!holding || running || sent!=cap) : (!running || sent>=cap))) { xt_wsr_ps(state); return false; }
    running=false;
    GPOC=STEP;
    timer1_disable();
    timer1_enable(TIM_DIV256,TIM_EDGE,TIM_SINGLE);
    arm_hold(937500,8); // 3 s at 80 MHz / 256
    xt_wsr_ps(state);
    if(keepCurrent) return holding; // preserve identical IHOLD and IRUN in the split test
    const uint8_t before=driver.IFCNT();
    if(driver.CRCerror || !holding) return false;
    driver.IHOLD_IRUN(0x303); // both current scales 3, no waiting for standstill
    uint8_t after=driver.IFCNT();
    return !driver.CRCerror && uint8_t(after-before)==1 && holding;
}

bool reef_cal_move(ReefBench &b, const ReefMove &m, bool resume, ReefStop &stop,bool fixed,unsigned guard,unsigned ma){
    stop=REEF_CONFIG_FAULT;
    reef_init(&b);
    b.guard_from=guard;
    if(ma!=200 && ma!=250 && ma!=300)return false;
    const unsigned scale=ma==200?5:ma==250?7:8;
    b.current_ma=ma;
    if(!reef_plan_make(&m,&b.plan,b.ramp_increment) || resume!=holding) return false;
    if(!resume){
        if(!configure(m.threshold,ma) || driver.irun()!=scale || driver.CRCerror) return false;
    } else if(!healthy() || !holding) return false;
    uint8_t before=driver.IFCNT();
    if(driver.CRCerror) return false;
    driver.SGTHRS(m.threshold);
    driver.IHOLD_IRUN(scale*0x101U);
    uint8_t after=driver.IFCNT();
    if(driver.CRCerror || uint8_t(after-before)!=2 || resume!=holding) return false;
    if(reefStats.timeouts || reefStats.bad)return false;
    if(!start_mode(b.plan.positive,b.plan.half_ticks,b.plan.count,b.plan.timeout_us,resume,fixed)) return false;
    b.minimum=UINT16_MAX;
    b.freeze_step=freeze_step;
    stop=reef_measure(&b,&hal,&m,micros());
    b.freeze_step=nullptr;
    b.sent=sent;
    if(fixed){
        if(stop!=REEF_PULSE_LIMIT || !b.valid || sent!=b.plan.count) return false;
        const auto &v=b.terminal_sample;
        if(b.terminal_sample_present && (v.sg>510 || (v.sg&1) || v.sg<=2U*m.threshold))return false;
    }else if(stop!=REEF_SG_ZERO && stop!=REEF_SG_LOW) return false;
    report.stage="HOLD_WRITE";
    if(!hold_end(fixed)) return false;
    b.sent=sent;
    report.stage="STEP_AFTER_DECISION";
    if((!fixed && b.sent!=b.decision_step) || !healthy() || abort_pending()) return false;
    delay(160);
    if(!holding || abort_pending() || !healthy()) return false;
    if(((report.status>>16)&31U)!=3U || !(report.status & 0x80000000U)){ report.stage="HOLD_VERIFY"; return false; }
    return holding;
}

// A split has exactly two bounded legs. Only C keeps ENN asserted across the pause.
enum class Leg { Normal, PauseOff, PauseOn, RestartOff, RestartOn, HoldAtZero, SweepStart, SweepSeek, SweepFree };
static bool segment(ReefBench &b, int delta, unsigned pps, unsigned ma,
                    bool stopAtZero, bool &hit, Leg leg, unsigned lower=1360, unsigned upper=1496){
    hit=false;
    reef_init(&b);
    const bool retain=leg==Leg::PauseOn || leg==Leg::SweepFree;
    const bool chain=leg==Leg::SweepSeek || leg==Leg::SweepFree;
    const bool onContact=leg==Leg::HoldAtZero || leg==Leg::SweepStart || leg==Leg::SweepSeek;
    const bool resume=leg==Leg::RestartOn || chain;
    const bool restart=resume || leg==Leg::RestartOff;
    if(holding!=resume) return fail(holdExpired ? "hold-watchdog-expired" : "leg-hold-state");
    if(ma!=200 && ma!=250 && ma!=300) return fail("leg-current");
    const unsigned scale=ma==200?5:ma==250?7:8;
    const ReefMove m={int16_t(delta),uint16_t(pps),1,false,delta>REEF_PULSE_MAX || delta<-REEF_PULSE_MAX};
    if(!reef_plan_make(&m,&b.plan,b.ramp_increment)) return fail("leg-plan");
    if(!restart){
        if(!configure(m.threshold,ma)) return fail("configure"); // see stage=
        const uint8_t before=driver.IFCNT();
        if(driver.CRCerror) return fail("current-write");
        driver.IHOLD_IRUN(scale*0x101U);
        const uint8_t after=driver.IFCNT();
        if(driver.CRCerror || uint8_t(after-before)!=1) return fail("current-write");
    } else if(!healthy() || driver.irun()!=scale || driver.CRCerror) return fail("health-before-leg");
    if(reefStats.timeouts || reefStats.bad){ halt(); return fail("uart-before-start"); }
    if(!start_mode(b.plan.positive,b.plan.half_ticks,
            b.plan.count,b.plan.timeout_us,resume,retain,restart)){ halt(); return fail("start"); }
    const uint32_t t0=micros();
    bool ok=true;
    while(running){
        if(abort_pending()){ ok=fail("serial-abort"); break; }
        if(uint32_t(micros()-t0)>b.plan.timeout_us){ ok=fail("leg-timeout"); break; }
        const uint16_t first=sent;
        if(first<REEF_MICROSTEPS){ yield(); continue; }
        uint16_t sg=0;
        if(!read_sg(&sg)){ ok=fail("sg-crc"); break; }
        if(sg>510 || (sg&1U)){ ok=fail("sg-range"); break; }
        if(reefStats.bad || reefStats.timeouts){ ok=fail("uart"); break; }
        if(b.used>=REEF_SAMPLE_MAX){ ok=fail("sample-overflow"); break; }
        const uint16_t last=sent;
        if(running && b.used<REEF_SAMPLE_MAX)
            b.samples[b.used++]={uint32_t(micros()-t0),first,last,sg,first>=b.plan.plateau+REEF_MICROSTEPS};
        // contact: a CRC-valid SG of 0 after the acceleration ramp
        if(stopAtZero && running && !sg && first>=b.plan.plateau+REEF_MICROSTEPS){ hit=true; break; }
        yield();
    }
    // A held reversal is allowed only at a plausible, settled SG stop.
    bool keep=false;
    if(expired) fail("move-watchdog-expired");
    else if(ok && retain){
        if(hit) fail("unexpected-contact");
        else if(!(keep=hold_end(true,true))) fail("hold-transition");
    } else if(ok && onContact){
        if(!hit) fail("no-contact");
        else if(sent<lower) fail("contact-too-early");
        else if(sent>upper) fail("contact-too-late");
        else if(!(keep=hold_end(false,true))) fail("hold-transition");
    }
    if(!keep) halt();
    b.sent=sent;
    bool valid=ok && (!(retain || onContact) || keep) && !expired;
    if(valid && !hit && sent!=b.plan.count) valid=fail("pulse-count");
    if(valid && (!b.used || !b.samples[b.used-1].settled)) valid=fail("no-settled-sample");
    if(valid && !healthy()) valid=fail("health-after-leg");
    if(valid && abort_pending()) valid=fail("serial-abort");
    if(valid && (reefStats.bad || reefStats.timeouts)) valid=fail("uart");
    if(!valid) halt();
    return valid;
}

bool reef_drive(ReefBench &b,int delta,unsigned pps,unsigned ma,bool seek,bool &hit){
    return segment(b,delta,pps,ma,seek,hit,Leg::Normal);
}

bool reef_split_leg(ReefBench &b,bool powered,bool second,bool &hit){
    const Leg leg=second ? (powered?Leg::RestartOn:Leg::RestartOff)
                         : (powered?Leg::PauseOn:Leg::PauseOff);
    const bool ok=segment(b,second?-350:-1200,1200,250,true,hit,leg);
    if(!ok || (!second && hit)){halt();return false;}
    return true;
}

bool reef_release_leg(ReefBench &b,bool powered,bool second,unsigned distance,bool &hit){
    hit=false;
    if(distance<128 || distance>256 || distance%32){halt();return false;}
    const Leg leg=second ? (powered?Leg::RestartOn:Leg::RestartOff)
                         : (powered?Leg::HoldAtZero:Leg::Normal);
    const bool ok=segment(b,second?int(distance):-1528,1200,250,true,hit,leg);
    const bool plausible=second ? (!hit && b.sent==distance)
                                : (hit && b.sent>=1360 && b.sent<=1496);
    if(!ok || !plausible){halt();return false;}
    return true;
}

// No halt/configure between validated legs. Timer1 owns the hold watchdog.
bool reef_sweep_leg(ReefBench &b,int delta,bool first,bool seek,unsigned lower,unsigned upper,bool &hit){
    hit=false;
    const unsigned count=delta<0?unsigned(-delta):unsigned(delta);
    if((first && !seek) || count<128 || count>3120 ||
       (seek && (!lower || lower>upper || upper>=count))){halt();return fail("leg-args");}
    Leg leg=first?Leg::SweepStart:(seek?Leg::SweepSeek:Leg::SweepFree);
    bool ok=segment(b,delta,1200,250,true,hit,leg,lower,upper);
    if(!ok){halt();return fail("leg");}
    if(hit!=seek){halt();return fail(hit?"unexpected-contact":"no-contact");}
    if(!holding){halt();return fail(holdExpired?"hold-watchdog-expired":"hold-lost");}
    // Verify ENN and STEP while held, including the first accepted move.
    uint32_t pins=driver.IOIN();
    if(driver.CRCerror || (pins>>24)!=0x21U || (pins&0x81U) ||
       bool(pins&0x200U)!=(delta>0) || !holding || abort_pending()){
        halt();return fail("held-pins");
    }
    return true;
}

const char *reef_fault(){ return faultName ? faultName : "none"; }
void reef_fault_reset(){ faultName=nullptr; holdExpired=false; }
bool reef_fail(const char *why){ return fail(why); }
unsigned reef_early_irq(){ return earlyIrq; }
unsigned reef_early_us(){ return earlyUs; }
void reef_early_reset(){ earlyIrq=0; earlyUs=0; }

int reef_phase(){ // electrical position 0..1023, -1 on UART error
    const uint16_t v=driver.MSCNT();
    return driver.CRCerror ? -1 : int(v);
}
