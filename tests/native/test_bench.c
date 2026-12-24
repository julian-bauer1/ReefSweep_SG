#include <assert.h>
#include <stdio.h>
#include "reef_app/cli.h"
#include "reef_app/controller.h"

static unsigned pos, end, calls;
static uint32_t now;
static bool live, fail, abort_move, bad_rx, timeout, dead, stuck, bad_end;
static uint16_t sg;
static bool configure(uint8_t t) { assert(!live && t); return !fail; }
static bool start(bool dir, const uint16_t *t, uint16_t count, uint32_t us) {
    (void)dir;
    assert(!live && count && count<=800 && t[0]==6250 && us<=2050000);
    calls++; live=true; pos=0; end=count; return true;
}
static void halt(void) {live=false;}
static bool active(void) {return live;}
static bool timed_out(void) {return dead;}
static uint16_t pulses(void) {return (uint16_t)pos;}
static void idle(void) {
    if (live && !stuck && ++pos >= end) live=false;
    now+=25;
}
static bool read_sg(uint16_t *value) {
    assert(live && pos>=16);
    for(int i=0;i<7;++i) idle();
    if (timeout) {dead=true;live=false;}
    if (abort_move) abort_move=false;
    *value=sg;
    return !bad_rx;
}
static bool healthy(void) {assert(!live);return !bad_end;}
static bool abort_pending(void) {return live && abort_move && pos>=8;}
static uint32_t time_us(void) {return now;}
static const ReefBenchHal hal = {
    configure,start,halt,active,timed_out,pulses,read_sg,healthy,abort_pending,time_us,idle
};
static ReefBench b;
static ReefStop run(const char *line) {
    ReefMove m;
    assert(reef_cli_parse(line,&m)==REEF_MOVE);
    ReefStop result=reef_run(&b,&hal,&m);
    assert(!live && b.sent<=b.plan.count && b.plan.count<=800);
    return result;
}
int main(void) {
    ReefMove m;
    assert(reef_cli_parse("  check ",&m)==REEF_CHECK);
    assert(reef_cli_parse("help",&m)==REEF_HELP);
    const char *invalid[]={"seekx","home","free -801 400 5","free 801 400 5",
        "free 0 400 5","free 1 800 0","free 1 800 256","free 1 900 5",
        "free1 400 5","free + 400 5","seek -200 2400 5","seek 20 3200 5",
        "free 2 400 5 foo","free 2 400 5 1","free 429496729600000000 400 5",
        "free 000040400 5","free +20 -400 5","free 1 400 5\r7",""};
    for (unsigned i=0;i<sizeof(invalid)/sizeof(*invalid);i++)
        assert(reef_cli_parse(invalid[i],&m)==REEF_INVALID);
    assert(reef_cli_parse("free -800 3200 255",&m)==REEF_MOVE && m.delta==-800);
    assert(reef_plan_make(&m,&b.plan) && b.plan.half_ticks[0]==6250);
    assert(b.plan.plateau==224 && b.plan.half_ticks[224]==781);
    assert(run("free 120 400 5")==REEF_BLOCKED && !calls);
    assert(reef_check(&b,&hal));
    assert(run("seek 120 400 5")==REEF_BLOCKED && !calls);
    now=UINT32_MAX-40;sg=50;
    assert(run("free 40 400 5")==REEF_PULSE_LIMIT && !b.allow_seek && b.sent==40);
    assert(run("free -240 800 5")==REEF_PULSE_LIMIT && b.allow_seek);
    assert(run("seek 50 800 5")==REEF_BLOCKED && !b.allow_seek);
    assert(run("free 240 800 5")==REEF_PULSE_LIMIT);
    assert(run("seek 180 400 5")==REEF_BLOCKED);
    assert(run("free 240 800 5")==REEF_PULSE_LIMIT);
    assert(run("seek 180 800 6")==REEF_BLOCKED);
    assert(run("free 240 800 5")==REEF_PULSE_LIMIT && b.allow_seek);
    sg=8;
    assert(run("seek 180 800 5")==REEF_LOW_IN_RAMP && b.sent<180);
    assert(run("seek 180 800 5")==REEF_BLOCKED);
    sg=50;
    assert(run("free 240 400 5")==REEF_PULSE_LIMIT && b.allow_seek);
    sg=10;
    assert(run("seek 160 400 5")==REEF_SG_LOW && !b.allow_seek && b.sent<160);
    for (unsigned i=0;i<3;i++) {
        const uint16_t invalid_sg[]={0,511,23};
        sg=invalid_sg[i]; assert(run("free 200 400 5")==REEF_ZERO_OR_INVALID && !b.allow_seek);
    }
    sg=50;
    assert(run("free 800 3200 5")==REEF_PULSE_LIMIT && !b.allow_seek);
    assert(run("free -800 1600 5")==REEF_PULSE_LIMIT && b.sent==800 && b.allow_seek);
    assert(reef_check(&b,&hal) && !b.allow_seek);
    abort_move=true;assert(run("free 80 400 5")==REEF_ABORT); abort_move=false;
    stuck=true;assert(run("free 40 400 5")==REEF_TIME_LIMIT); stuck=false;
    timeout=true;assert(run("free 80 400 5")==REEF_TIME_LIMIT);timeout=dead=false;
    bad_rx=true;assert(run("free 100 400 5")==REEF_DRIVER_FAULT && !b.checked);bad_rx=false;
    assert(reef_check(&b,&hal));
    bad_end=true;assert(run("free 200 400 5")==REEF_DRIVER_FAULT && !b.allow_seek && !b.checked);bad_end=false;
    assert(reef_check(&b,&hal)); fail=true;
    assert(run("free 100 400 5")==REEF_CONFIG_FAULT && !b.checked && !b.sent);
    assert(!reef_check(&b,&hal));
    puts("PASS: CLI, timing, interlocks, direction, one-shot search, input abort, driver errors");
}
