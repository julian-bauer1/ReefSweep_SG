#include <assert.h>
#include <stdio.h>
#include <limits.h>
#include "reef_app/cli.h"
#include "reef_app/controller.h"

static unsigned pos, end, calls, configured_ma, configured_threshold;
static uint32_t now;
static bool live, fail, abort_move, bad_rx, timeout, dead, stuck, bad_end, dir;
static uint16_t sg, startup_sg, settled_at, contact_at, contact_sg;
static unsigned contact_reads, startup_reads;
static bool use_startup, use_contact, transient_low;
static bool configure(uint8_t t, uint16_t ma) {
    assert(!live && t && ma>=200 && ma<=300);
    configured_ma=ma; configured_threshold=t; return !fail;
}
static bool start(bool positive, const uint16_t *t, uint16_t count, uint32_t us) {
    assert(!live && count && count<=REEF_PROBE_MAX && t[0]==6250 && us<=4250000);
    calls++; live=true; pos=0; end=count; dir=positive; contact_reads=startup_reads=0; return true;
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
    unsigned first=pos;
    for(int i=0;i<7;++i) idle();
    if (timeout) {dead=true;live=false;}
    if (use_startup && first < settled_at) { *value=startup_sg; startup_reads++; }
    else if (use_contact && first>=contact_at) {
        *value=transient_low && contact_reads ? sg : contact_sg; contact_reads++;
    } else *value=sg;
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
    ReefMove m;uint16_t v=0;
    assert(reef_cli_parse(line,&m,&v)==REEF_MOVE);
    ReefStop result=reef_run(&b,&hal,&m);
    assert(!live && b.sent<=b.plan.count && b.plan.count<=REEF_PROBE_MAX);
    return result;
}
static void baseline(const char *line) {
    sg=58;use_contact=false;use_startup=false;
    assert(run(line)==REEF_PULSE_LIMIT && b.allow_seek);
}
static unsigned freezes;
static uint16_t freeze_mock(void){++freezes;return pulses();}
int main(void) {
    ReefMove m;uint16_t v=0;
    reef_init(&b);
    assert(b.current_ma==300 && b.ramp_increment==200 && b.confirmations==1);
    assert(reef_cli_parse("  check ",&m,&v)==REEF_CHECK);
    assert(reef_cli_parse("help",&m,&v)==REEF_HELP);
    assert(reef_cli_parse("settings",&m,&v)==REEF_SETTINGS);
    assert(reef_cli_parse("current 225",&m,&v)==REEF_CURRENT && v==225);
    assert(reef_cli_parse("ramp 300",&m,&v)==REEF_RAMP && v==300);
    assert(reef_cli_parse("confirm 2",&m,&v)==REEF_CONFIRM && v==2);
    const char *invalid[]={"probe 3201 1600 15","probe 200 400 15","probe 200 3200 15","probe 0 1600 15","seekx","home","free -801 400 5","free 801 400 5",
        "free 0 400 5","free 1 800 0","free 1 800 256","free 1 900 5",
        "seek 241 1600 15","seek -241 1600 15","free1 400 5","free + 400 5","seek -200 2400 5","seek 20 3200 5",
        "free 2 400 5 foo","free 2 400 5 1","free 429496729600000000 400 5",
        "free 000040400 5","free +20 -400 5","free 1 400 5\r7","",
        "current 0","current 301","current 224","current -250","ramp 500","ramp 250",
        "confirm 0","confirm 3","confirm2","settings now","hold 1"};
    for (unsigned i=0;i<sizeof(invalid)/sizeof(*invalid);i++)
        assert(reef_cli_parse(invalid[i],&m,&v)==REEF_INVALID);
    assert(reef_cli_parse("free -800 3200 255",&m,&v)==REEF_MOVE && m.delta==-800);
    assert(reef_plan_make(&m,&b.plan,200) && b.plan.half_ticks[0]==6250);
    assert(b.plan.plateau==224 && b.plan.half_ticks[224]==781);
    assert(!reef_plan_make(&m,&b.plan,0));
    const unsigned rates[]={400,800,1200,1600,2400,3200};
    unsigned cases=0;
    for (unsigned r=0;r<6;r++) for (unsigned ramp=100;ramp<=400;ramp+=100)
        for (int d=-1;d<=1;d+=2) for (int n=1;n<=800;n++) {
            ReefMove p={(int16_t)(n*d),rates[r],15,false,false};
            assert(reef_plan_make(&p,&b.plan,ramp));
            assert(b.plan.count==n && b.plan.positive==(d>0) && b.plan.timeout_us<=4250000U);
            for (int j=1;j<n;j++) assert(b.plan.half_ticks[j]<=b.plan.half_ticks[j-1]);
            if (n>b.plan.plateau) assert(b.plan.half_ticks[b.plan.plateau]==2500000U/rates[r]);
            ++cases;
        }
    printf("PASS: %u bounded motion plans across lengths, rates, ramps and directions\n",cases);

    assert(run("free 120 400 5")==REEF_BLOCKED && !calls);
    assert(reef_check(&b,&hal));
    assert(run("seek 180 400 5")==REEF_BLOCKED && !calls);
    now=UINT32_MAX-40;sg=50;
    assert(run("free 40 400 5")==REEF_PULSE_LIMIT && !b.allow_seek && b.sent==40);
    baseline("free -240 1600 15"); assert(!dir);
    assert(run("seek 200 1600 15")==REEF_BLOCKED && !b.allow_seek);
    baseline("free 240 1600 15"); assert(dir);
    assert(run("seek 200 1200 15")==REEF_BLOCKED);
    baseline("free 240 1600 15");
    assert(run("seek 200 1600 16")==REEF_BLOCKED);
    baseline("free 240 1600 15");
    assert(run("seek 120 1600 15")==REEF_BLOCKED); // shorter than startup+32
    baseline("free 240 1600 15");
    assert(reef_set_current(&b,275)&&!b.checked&&!b.allow_seek);
    assert(run("seek 200 1600 15")==REEF_BLOCKED);
    assert(!reef_set_current(&b,350));
    assert(reef_check(&b,&hal) && configured_ma==275);
    assert(reef_set_current(&b,300) && reef_check(&b,&hal));
    assert(reef_set_ramp(&b,300) && !b.checked && reef_check(&b,&hal));
    assert(reef_set_ramp(&b,200) && reef_check(&b,&hal));

    // Replayed startup zero/low, then actual contact 26 from user's log.
    // 1600pps, ramp 200: 112-edge settling gate, contact after 176.
    for (int d=-1;d<=1;d+=2) {
        const char *free_line=d>0?"free 240 1600 15":"free -240 1600 15";
        const char *seek_line=d>0?"seek 200 1600 15":"seek -200 1600 15";
        use_startup=true;settled_at=112;startup_sg=0;sg=58;
        assert(run(free_line)==REEF_PULSE_LIMIT && b.allow_seek && b.startup_zero>0);
        use_contact=true;contact_at=176;contact_sg=26;
        assert(run(seek_line)==REEF_SG_LOW && b.sent<200 && b.sent>=176);
        assert(b.decision_step>=176 && b.sent>=b.decision_step && b.decision_us<=b.disabled_us);
        assert(b.first_low_step==b.decision_step && b.startup_zero>0 && !b.allow_seek);
        assert(run(seek_line)==REEF_BLOCKED);
        use_contact=false;use_startup=false;
    }
    puts("PASS: both directions, ramp zero ignored only before gate; SG=26 stops at threshold 15");

    // Same threshold, inadequate free margin, no permission.
    sg=36;
    assert(run("free 240 1600 15")==REEF_PULSE_LIMIT && !b.allow_seek);
    sg=26;
    assert(run("free 240 1600 15")==REEF_SG_LOW && !b.allow_seek);
    baseline("free 240 1600 15"); use_contact=true;contact_at=176;contact_sg=0;
    assert(run("seek 200 1600 15")==REEF_SG_ZERO && !b.allow_seek);
    use_contact=false;
    // Confirmation mode needs separate full-step data and rejects transient dips.
    assert(reef_set_confirmations(&b,2) && reef_check(&b,&hal));
    baseline("free 320 1600 15");use_contact=true;contact_at=144;contact_sg=26;
    assert(run("seek 240 1600 15")==REEF_SG_LOW && b.low_count==2);
    assert(b.decision_step >= b.first_low_step+16);
    baseline("free 320 1600 15");use_contact=true;contact_at=144;contact_sg=26;transient_low=true;
    assert(run("seek 240 1600 15")==REEF_PULSE_LIMIT && !b.allow_seek);
    transient_low=false;use_contact=false;
    assert(reef_set_confirmations(&b,1) && reef_check(&b,&hal));
    puts("PASS: low-margin baseline denied, transient dips, spaced two-sample confirmation and zero stop");

    // Corrupt readings always stop, even during startup.
    for (unsigned i=0;i<2;i++) {
        const uint16_t invalid_sg[]={511,23};
        sg=invalid_sg[i]; assert(run("free 200 1600 5")==REEF_INVALID_SG && !b.checked);
        assert(reef_check(&b,&hal));
    }
    sg=50;
    assert(run("free 800 3200 5")==REEF_PULSE_LIMIT && !b.allow_seek);
    assert(run("free -800 1600 5")==REEF_PULSE_LIMIT && b.sent==800 && b.allow_seek);
    assert(reef_check(&b,&hal) && !b.allow_seek);
    abort_move=true;assert(run("free 80 400 5")==REEF_ABORT && !b.checked); abort_move=false;
    assert(reef_check(&b,&hal));
    stuck=true;assert(run("free 40 400 5")==REEF_TIME_LIMIT && !b.checked); stuck=false;
    assert(reef_check(&b,&hal));
    timeout=true;assert(run("free 80 400 5")==REEF_TIME_LIMIT && !b.checked);timeout=dead=false;
    assert(reef_check(&b,&hal));
    bad_rx=true;assert(run("free 100 1600 5")==REEF_DRIVER_FAULT && !b.checked);bad_rx=false;
    assert(reef_check(&b,&hal));
    bad_end=true;assert(run("free 200 400 5")==REEF_DRIVER_FAULT && !b.allow_seek && !b.checked);bad_end=false;
    assert(reef_check(&b,&hal)); fail=true;
    assert(run("free 100 400 5")==REEF_CONFIG_FAULT && !b.checked && !b.sent);
    assert(!reef_check(&b,&hal));
    assert(configured_threshold==5);
    puts("PASS: CLI, timing, interlocks, settings, one-shot search, input abort, driver errors");
    fail=false; assert(reef_check(&b,&hal));
    sg=58;use_contact=true;contact_at=1650;contact_sg=26;
    assert(run("probe 1750 1600 15")==REEF_SG_LOW && b.sent>=1650 && !b.checked);
    assert(run("probe 1750 1600 15")==REEF_BLOCKED);
    assert(reef_check(&b,&hal));
    assert(run("probe -1750 1600 15")==REEF_SG_LOW && !dir && !b.checked);
    assert(reef_check(&b,&hal));
    use_contact=false;
    assert(run("probe 3200 800 5")==REEF_PULSE_LIMIT && b.sent==3200 && !b.checked);
    puts("PASS: extended probe both directions, one-shot interlock, 360 degree hard limit");
    // Contact response spanning a hard pulse limit is diagnostic only.
    // Mock reads begin on pulse 16, 24, 32, ... and take 7 pulses.
    assert(reef_check(&b,&hal)); sg=58;use_contact=true;contact_at=192;contact_sg=0;
    assert(run("probe 198 1600 15")==REEF_PULSE_LIMIT);
    assert(b.terminal_sample_present && b.terminal_sample.sg==0 &&
           b.terminal_sample.last==198 && !b.decision_step);
    assert(reef_check(&b,&hal)); use_contact=false;
    assert(run("probe -240 1600 15")==REEF_PULSE_LIMIT && !b.decision_step);
    puts("PASS: terminal reply recorded without misclassifying hard cutoff");
    reef_init(&b); b.freeze_step=freeze_mock; sg=40;use_contact=true; contact_at=192; contact_sg=10;transient_low=false;
    assert(reef_check(&b,&hal));assert(run("probe 300 1200 10")==REEF_SG_LOW);
    assert(freezes==1 && b.sent==b.decision_step);
    puts("PASS: latch invoked only on terminal contact");
}
