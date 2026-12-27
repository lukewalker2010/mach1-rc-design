"""Candidate two-domain power architecture. See doc 50.

Propulsion pack feeds the engine directly and a 12 V buck rail; duplicated 2S
packs feed the flight-control side. Loads marked ASSUMED are not measured.
"""
CELL_MIN_V, CELL_NOM_V, CELL_MAX_V = 3.3, 3.7, 4.2
ENGINE_V = (10.0, 35.0)        # P550-PRO datasheet V1.1 p1
BUCK_V = (13.3, 50.0)          # tighter of Pololu #4095 (13.3-50 V) and #5677 (12-60 V)
BUCK_EFF = 0.90                # low end of the maker's 90-95% typical range
START_W = 300.0                # JetCat PRO manual peak start-up power
RUN_W = 150.0                  # ASSUMED; no published P550 figure found
START_S, FLIGHT_S, GROUND_S = 60.0, 300.0, 120.0   # ASSUMED durations
AB_A_12V, AB_S = 10.0, 40.0   # reservation until a pump is qualified; 23 §5 had 2.3 A
FC_AVG_W = 1.5 * 7.4 + 5 * 1.7 / 0.90   # ASSUMED 0.5 A average x 3 tail servos; logic 23 §5
USABLE = 0.80


def pack_window(cells):
    if not isinstance(cells, int) or cells < 1:
        raise ValueError("cells must be a positive integer")
    return cells * CELL_MIN_V, cells * CELL_MAX_V


def compatible(cells, window):
    lo, hi = pack_window(cells)
    return lo >= window[0] and hi <= window[1]


def propulsion_energy_wh(starts=2):
    """Starts plus running plus afterburner for one flight; pack is swapped or
    recharged between flights, which rule 3.6 allows. The run duration covers
    engine cooling only if GROUND_S does; this must be measured."""
    return (starts * START_W * START_S + RUN_W * (FLIGHT_S + GROUND_S)
            + 12 * AB_A_12V * AB_S / BUCK_EFF) / 3600


def required_ah(energy_wh, cells):
    return energy_wh / (cells * CELL_NOM_V * USABLE)


def flight_control_ah(minutes=20.0):
    """Capacity of EACH pack so either one alone lasts `minutes`."""
    return FC_AVG_W * minutes / 60 / (2 * CELL_NOM_V * USABLE)


def main():
    for cells in range(2, 9):
        lo, hi = pack_window(cells)
        print(f"{cells}S {lo:.1f}-{hi:.1f} V: engine {'ok' if compatible(cells, ENGINE_V) else 'NO'}, "
              f"12 V buck {'ok' if compatible(cells, BUCK_V) else 'NO'}")
    e = propulsion_energy_wh()
    lo = pack_window(6)[0]
    print(f"Propulsion energy {e:.1f} Wh -> 6S {required_ah(e, 6):.2f} Ah minimum")
    print(f"Start peak at 6S cutoff: {START_W/lo:.1f} A; 12 V rail draw {12*AB_A_12V/BUCK_EFF/lo:.2f} A")
    print(f"Each 2S flight-control pack for 20 min alone: {flight_control_ah():.2f} Ah")


if __name__ == "__main__":
    main()
