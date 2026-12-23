#!/bin/bash
# Every test, on the netlist exported from the KiCad schematic: nine groups side by side, half an hour to an hour on 32 cores. Results: out/*_checks.csv, plots/*.png. Summary: out/summary.txt
# QPP_PROJECT may point to a frozen copy of the project, QPP_JOBS sets the simulations per group (default 6).
cd "$(dirname "$0")"; export QPP_JOBS=${QPP_JOBS:-6}; : > out/summary.txt
g(){ local n=$1; shift; ( nice -n 5 ./run_suite.sh "$@"; echo "group $n done" ) >> out/summary.txt 2>&1; }
g 1 tb15_startup tb09_esr &
g 2 tb02_ranging tb17_restart tb19_event_capture &
g 3 tb23_supply_lead tb16_protection tb08_reverse tb21_reverse_detector tb05_source tb06_ammeter tb07_current_limit tb03_range_transients tb01_afe_ti &
g 4 tb12_power tb04_loop_stability tb11_buck tb10_acquisition tb13_logic tb14_accuracy tb18_bank_limits tb22_clock_edges tb25_vin_ripple &
QPP_CHANNEL=4 g 5 tb15_startup tb02_ranging &
QPP_CHANNEL=4 g 6 tb23_supply_lead tb17_restart tb16_protection tb08_reverse tb21_reverse_detector tb05_source tb06_ammeter tb07_current_limit &
g 7 tb20_firmware_rules &
g 8 tb24_ammeter_rules &
g 9 tb26_heat tb27_copper &
wait; echo "all groups done: $(grep -c ' exit 0' out/summary.txt) test files passed, $(grep -c 'exit [1-9]' out/summary.txt) did not" >> out/summary.txt; ! grep -q 'exit [1-9]' out/summary.txt
