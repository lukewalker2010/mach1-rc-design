#include "ab_safety.h"
#include <math.h>
#include <string.h>

void ab_init(ab_ctx *c) {
    memset(c, 0, sizeof *c);
    c->need_recycle = true;         /* switches must be seen OFF after any reset */
}

static bool positive(float v) { return isfinite(v) && v > 0.0f; }

bool ab_limits_valid(const ab_limits *l) {
    return positive(l->min_rpm_pct) && positive(l->min_throttle_pct) && positive(l->min_mach)
        && positive(l->max_egt_k) && positive(l->max_wall_k) && positive(l->min_fuel_pa) && positive(l->max_pump_a)
        && isfinite(l->max_fuel_pa) && l->max_fuel_pa > l->min_fuel_pa
        && positive(l->min_bus_v) && positive(l->nozzle_open_min) && l->nozzle_open_min <= 1.0f
        && l->max_rc_age_ms && l->max_sensor_age_ms && l->max_tick_ms && l->nozzle_timeout_ms
        && l->light_timeout_ms && l->pressure_grace_ms && l->flameout_ms
        && l->max_burn_ms && l->purge_ms && l->rest_ms;
}

static bool finite_inputs(const ab_inputs *in) {
    return isfinite(in->rpm_pct) && isfinite(in->throttle_pct) && isfinite(in->mach)
        && isfinite(in->egt_k) && isfinite(in->wall_k) && isfinite(in->fuel_pa) && isfinite(in->pump_a)
        && isfinite(in->bus_v) && isfinite(in->nozzle_pos);
}

/* Faults that end a burn in any state, most urgent first. */
static ab_reason common_fault(const ab_limits *l, const ab_inputs *in) {
    if (in->abort_cmd) return AB_PILOT_ABORT;
    if (in->rc_age_ms > l->max_rc_age_ms) return AB_RC_LOST;
    if (in->sensor_age_ms > l->max_sensor_age_ms || !finite_inputs(in)) return AB_BAD_SENSOR;
    if (!in->burn_loop_ok) return AB_BURN_THROUGH;
    if (in->egt_k > l->max_egt_k) return AB_ENGINE_EGT;
    if (in->wall_k > l->max_wall_k) return AB_OVERTEMP;
    if (in->rpm_pct < l->min_rpm_pct) return AB_LOW_RPM;
    if (in->throttle_pct < l->min_throttle_pct) return AB_LOW_THROTTLE;
    if (in->pump_a > l->max_pump_a) return AB_PUMP_CURRENT;
    if (in->fuel_pa > l->max_fuel_pa) return AB_PRESSURE;
    if (in->bus_v < l->min_bus_v) return AB_LOW_VOLTAGE;
    return AB_OK;
}

static void enter(ab_ctx *c, ab_state s) {
    c->state = s;
    c->in_state_ms = 0;
    c->no_flame_ms = 0;
}

/* Fuel stops now; the nozzle stays open through the purge. */
static void stop(ab_ctx *c, ab_reason why, uint32_t now_ms) {
    c->reason = why;
    c->need_recycle = true;
    if (c->state == AB_LIGHTING || c->state == AB_BURN) {
        c->burned = true;
        c->last_burn_ms = now_ms;
    }
    enter(c, c->state == AB_ARMED ? AB_OFF : AB_PURGE);
}

ab_outputs ab_step(ab_ctx *c, const ab_limits *l, const ab_inputs *in, uint32_t now_ms) {
    uint32_t dt = c->started ? now_ms - c->last_ms : 0;   /* wrap-safe */
    c->started = true;
    c->last_ms = now_ms;
    c->in_state_ms += dt;

    ab_reason fault = !ab_limits_valid(l) ? AB_NOT_READY
                    : dt > l->max_tick_ms ? AB_TIMING : common_fault(l, in);
    bool rc_fresh = in->rc_age_ms <= l->max_rc_age_ms;
    /* Only a live command counts as the pilot having switched off. */
    if (rc_fresh && !in->arm_cmd && !in->fire_cmd && !in->abort_cmd) c->need_recycle = false;

    switch (c->state) {
    case AB_OFF:
        if (fault == AB_OK && in->arm_cmd && !in->fire_cmd && !c->need_recycle) enter(c, AB_ARMED);
        break;
    case AB_ARMED:
        if (fault != AB_OK) { stop(c, fault, now_ms); break; }
        if (!in->arm_cmd) { enter(c, AB_OFF); break; }
        if (in->fire_cmd) {
            bool rested = !c->burned || now_ms - c->last_burn_ms >= l->rest_ms;
            /* Flame seen with no fuel means a failed detector or a leak. */
            if (!rested || in->flame || in->mach < l->min_mach) stop(c, AB_NOT_READY, now_ms);
            else enter(c, AB_OPENING);
        }
        break;
    case AB_OPENING:
        if (fault != AB_OK) stop(c, fault, now_ms);
        else if (!in->fire_cmd || !in->arm_cmd) stop(c, AB_OK, now_ms);
        else if (in->nozzle_pos >= l->nozzle_open_min) enter(c, AB_LIGHTING);
        else if (c->in_state_ms >= l->nozzle_timeout_ms) stop(c, AB_NOZZLE, now_ms);
        break;
    case AB_LIGHTING:
    case AB_BURN:
        c->no_flame_ms = in->flame ? 0 : c->no_flame_ms + dt;
        if (fault != AB_OK) stop(c, fault, now_ms);
        else if (!in->fire_cmd || !in->arm_cmd) stop(c, AB_OK, now_ms);
        else if (in->nozzle_pos < l->nozzle_open_min) stop(c, AB_NOZZLE, now_ms);
        else if (in->fuel_pa < l->min_fuel_pa
                 && (c->state == AB_BURN || c->in_state_ms >= l->pressure_grace_ms))
            stop(c, AB_PRESSURE, now_ms);
        else if (c->state == AB_LIGHTING) {
            if (in->flame && in->fuel_pa >= l->min_fuel_pa) enter(c, AB_BURN);
            else if (c->in_state_ms >= l->light_timeout_ms) stop(c, AB_NO_LIGHT, now_ms);
        } else if (c->no_flame_ms >= l->flameout_ms) stop(c, AB_FLAMEOUT, now_ms);
        else if (c->in_state_ms >= l->max_burn_ms) stop(c, AB_OK, now_ms);
        break;
    case AB_PURGE:
        /* Stay open while anything still burns, however long that takes. */
        if (in->flame) c->in_state_ms = 0;
        if (c->in_state_ms >= l->purge_ms) enter(c, AB_OFF);
        break;
    default:
        ab_init(c);
        c->started = true;
        c->last_ms = now_ms;
    }

    ab_outputs out = {0};
    bool fuel = c->state == AB_LIGHTING || c->state == AB_BURN;
    out.valve_open = fuel;
    out.pump_on = fuel;
    out.igniter_on = c->state == AB_LIGHTING;
    out.nozzle_open = fuel || c->state == AB_OPENING || c->state == AB_PURGE;
    return out;
}
