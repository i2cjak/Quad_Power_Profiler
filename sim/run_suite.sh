#!/bin/bash
# Run testbenches one after another; arguments: the testbench names. QPP_CHANNEL picks the channel (default 1).
cd "$(dirname "$0")"; P=sch_; [ "${QPP_CHANNEL:-1}" = 1 ] || P=sch${QPP_CHANNEL}_
rc=0
for t in "$@"; do s=$SECONDS; python3 tb/$t.py > out/$P$t.log 2>&1; r=$?; echo "$P$t exit $r: $(grep -c '^PASS' out/$P$t.log) pass, $(grep -c '^FAIL' out/$P$t.log) fail, $((SECONDS-s)) s"; [ $r = 0 ] || rc=1; done
exit $rc
