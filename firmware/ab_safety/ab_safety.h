/* Afterburner sequence and fuel-cut logic. Portable C99, no hardware access.
 * DEVELOPMENT CODE: host-tested only (tests/test_ab_safety.py), never run on
 * the target, never connected to a valve. See 53_abort_and_control_logic.md.
 *
 * The caller samples inputs, calls ab_step() every tick, then writes outputs.
 * This is one of two series fuel cuts. The other is a separate switch driven by
 * the receiver, which must work with this processor stopped.
 */
#ifndef AB_SAFETY_H
#define AB_SAFETY_H
#include <stdbool.h>
#include <stdint.h>

typedef enum { AB_OFF, AB_ARMED, AB_OPENING, AB_LIGHTING, AB_BURN, AB_PURGE } ab_state;

typedef enum {
    AB_OK, AB_PILOT_ABORT, AB_RC_LOST, AB_BAD_SENSOR, AB_LOW_RPM, AB_LOW_THROTTLE,
    AB_OVERTEMP, AB_NO_LIGHT, AB_FLAMEOUT, AB_PRESSURE, AB_PUMP_CURRENT,
    AB_LOW_VOLTAGE, AB_NOZZLE, AB_TIMING, AB_NOT_READY, AB_ENGINE_EGT,
    AB_BURN_THROUGH
} ab_reason;

/* All limits come from the caller so each has one reviewed source. */
typedef struct {
    float min_rpm_pct, min_throttle_pct, min_mach;
    float max_egt_k;                /* engine exhaust: rises if the throat chokes */
    float max_wall_k, min_fuel_pa, max_fuel_pa, max_pump_a, min_bus_v;
    float nozzle_open_min;          /* measured position, 0 closed .. 1 open.
                                       Fixed nozzle: feed nozzle_pos = 1 */
    uint32_t max_rc_age_ms, max_sensor_age_ms, max_tick_ms;
    uint32_t nozzle_timeout_ms, light_timeout_ms, pressure_grace_ms, flameout_ms;
    uint32_t max_burn_ms, purge_ms, rest_ms;
} ab_limits;

typedef struct {
    bool abort_cmd, arm_cmd, fire_cmd, flame;
    bool burn_loop_ok;              /* wire loop round the burner wrap: true only while unbroken */
    uint32_t rc_age_ms, sensor_age_ms;
    float rpm_pct, throttle_pct, mach, egt_k, wall_k, fuel_pa, pump_a, bus_v, nozzle_pos;
} ab_inputs;

typedef struct { bool valve_open, pump_on, igniter_on, nozzle_open; } ab_outputs;

typedef struct {
    ab_state state;
    ab_reason reason;               /* why the last burn ended or was refused */
    uint32_t in_state_ms, no_flame_ms, last_ms, last_burn_ms;
    bool started, burned, need_recycle;
} ab_ctx;

void ab_init(ab_ctx *c);
bool ab_limits_valid(const ab_limits *l);
ab_outputs ab_step(ab_ctx *c, const ab_limits *l, const ab_inputs *in, uint32_t now_ms);
#endif
