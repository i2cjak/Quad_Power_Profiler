# What became of the review findings

The reviews and this file were written by language models while the design was made. "The user" who asked for a change or approved one is the person the instrument is designed for. In the rules of `DESIGN.md` it is whoever operates the instrument. Commit numbers in the reviews belong to a private history and do not exist in the public repository.

| Review | Schematic it looked at | Findings |
|---|---|---|
| `ASTRA_REVIEW.md`, 22 December 2026 | first complete schematic, 885 parts | 26 (R1 to R26) |
| `ASTRA_REVIEW_2.md`, 22 December 2026 | after the first corrections, 990 parts | 14 new ones (N1 to N14) |
| `ASTRA_REVIEW_3.md`, 22 December 2026 | after the second corrections, 1162 parts | 12 new ones (P1 to P12) |
| `ASTRA_REVIEW_4.md`, 22 December 2026 | after the approved removals, 1037 parts | 11 new ones (Q1 to Q11) |
| `ASTRA_REVIEW_4_CLOSING.md`, 22 December 2026 | after the corrections of Q1 to Q11, 1057 parts | 10 new ones (S1 to S10) |
| `ASTRA_REVIEW_5.md`, 22 December 2026 | board, Gerbers, case and all documents, 1058 parts | 10 new ones (T1 to T10) |
| `ASTRA_REVIEW_6.md`, 23 December 2026 | after the corrections of T1 to T10, 1071 parts | 9 new ones (U1 to U9) |
| `ASTRA_REVIEW_7.md`, 23 December 2026 | after the corrections of U1 to U9, 1072 parts | 7 new ones (V1 to V7) |
| First run of the eighth review, 23 December 2026, broken off by the service it ran on. There is no report, only partial results | after the corrections of V1 to V7, 1080 parts | 3 new ones from its partial results (W1 to W3) |
| `ASTRA_REVIEW_8.md`, 23 December 2026 | after the corrections of W1 to W3, 1084 parts | 8 new ones (X1 to X8) |
| `ASTRA_REVIEW_9.md`, 23 December 2026 | after the corrections of X1 to X8, 1084 parts | 9 new ones (Y1 to Y9) |
| `ASTRA_REVIEW_10.md`, 23 December 2026 | after the answers to Y1 to Y9, the same 1084 parts. **Yes to the order** | 8 new ones (Z1 to Z8), none of them has to be settled before the order |

After the third review the user asked for fewer parts and approved a list of removals. Some of them undo earlier fixes on purpose; see "Approved removals". This document describes the present schematic (1084 parts). Component numbers are those of channel 1; channels 2 to 4 have the same parts in the 300s, 400s and 500s, and ESR 2 repeats ESR 1 in the 700s.

**Result:** no finding was rejected. Three stay open, because paper and simulation cannot close them: R9 in part (MCU timing and USB load need a development kit), R13 in part (leakage at 200 nA needs a measurement) and R20 (stock). For three findings (N8 and P4, P6, and part of P8) the user chose firmware or a simpler circuit instead of more hardware.

"Checked by" names the test in `sim/REPORT.md`. All 2432 checks pass. These are simulations, not measurements.

## After the reviews: heat and copper

Tests tb26 (heat in the closed case) and tb27 (voltage drop in the copper) were added after the tenth review, so no reviewer has seen them. No part, track or value changed. They changed these documents:

- Rule 17 watches the load of the channels too, not only the thermometer of the MCU.
- "Limits to know" in `DESIGN.md` states a highest room temperature of 33 °C in the hottest use and the errors after a warm-up under load.
- The copper adds 13.5 mV at 1 A and 17 mV at 1.25 A. `DESIGN.md` said "at most 15 mV at 1.25 A", which was wrong.
- `mfg/ORDER.md` asks for more temperatures and a warm-up test on the first boards.

## Tenth review: yes to the order

The reviewer answered: yes, one prototype run of the assembled board and one milled case can be ordered. The two older conditions stay: the MCU supplied by the customer, and fill and cap (or written acceptance with X-ray) for the nine vias under U1101. The eight points below concern documents, rules and tests. They were corrected after that review; the reviewer has not looked at these corrections. No part, track or value changed.

| ID | Severity | Finding | What changed | Checked by |
|---|---|---|---|---|
| Z1 | High | Load pulses "for ever" at any frequency take C247 above the maker's ripple rating: 1.2 A at 990 Hz from a supply of 0.5 Ω gives 1.9 times the rating, 2.6 times with a larger C247 and ripple in step | **The limit is stricter and simpler:** everything that repeats, ripple and load pulses together, may move VIN at the socket by at most 0.15 V peak to peak. A supply with its lead of up to 0.1 Ω keeps that. Pulses at 1 kHz and faster are free. The bench check has its supply, duty, measured values and a temperature at which to stop | tb25, new: both kinds alone and in step, C247 20 % larger, harmonic by harmonic. The case of the reviewer is in it as not allowed |
| Z2 | Medium | U was the voltage without load in rule 7, but the voltage under load in "Limits to know" | One definition: U is the voltage without load. The other paragraph speaks of VIN under load and says to measure and state again after a correction for the lead | `DESIGN.md` |
| Z3 | Medium | The table of permitted currents holds for nominal branches. A real unit can pick other branches near the border of a row: 0.832 Ω at 5 V allows 0.34 A, the table says 0.75 A | The figure that the instrument works out from its own measured branches is the one that counts, and it is the one on the display. The table is a guide for nominal branches | tb20: 24 units with resistors of their own, 4032 settings: at the shown current no counter grows. 0.5 % of them allow less than the table |
| Z4 | Medium | tb09 divided by the current inside of the instrument, not by that of the fixture, and read the 220 Ω branch before it was stable: a real fixture would have been 13 % off | Rule 16 asks for the current of the fixture and says how long to wait. The test does the same | tb09, with settings of 35.5, 100 and 220 Ω as well |
| Z5 | Medium | The order of the first measurements tested the banks before the calibration that rule 12 needs | Calibration comes third, before every test of a protection limit | `mfg/ORDER.md` |
| Z6 | Low | The steps between the settings were those of nominal branches | Stated for real units: 4 %, 10.5 % and 39 %; lowest value for every unit 0.08 Ω. The nominal figures are named as such | tb09: 304 units with resistors and switches within their tolerance |
| Z7 | Low | Test and text allowed different voltages over the start value; the margin of the threshold left out the bypass switch; "3 ms" was too short | 80 mV in both. The margin counts the bypass switch and the errors that rule 16 allows. 3 to 5 ms until the channel is off | tb24, on channel 1 with the bypass switch in the path |
| Z8 | Low | A thin gap pad of 8 × 8 mm would touch the neighbours of R601 | 3.9 × 8 mm | `mech/ENCLOSURE.md`, `mech/hardware.csv`, `mfg/ORDER.md` |

Closed by the reviewer: Y3, Y4, Y5, Y7, Y8 and Y9. Y1, Y2 and Y6 went on as Z1, Z2, Z6 and Z7.

## Ninth review: fourth closing check

The reviewer found no fault in the board, the Gerbers, the drill files, the parts list, the placement file and the case. No part, no track and no value changed after this review: the answers are limits of use, calibration, tests and documents. Some of them were corrected again after the tenth review, see above.

| ID | Severity | Finding | What changed | Checked by |
|---|---|---|---|---|
| Y1 | High | A wrong supply of 1.8 V behind 0.97 Ω, with 0.8 V stated: a load pulse of 1 A pulls VIN down to 0.83 V. When the pulse ends, VIN goes up through the setpoint, and the load gets 1.59 V before the regulator takes over. The document had promised at most 1.02 V for every wrong supply | **The promise is withdrawn.** The limit of rule 7 is now described as a help against a wrong setting, not as a guarantee: it holds while VIN stays above the start value. The stated voltage has to be the voltage of the supply without load; the user measures it before arming and after every change. A load that does not stand that voltage must not be connected. The lasting limit stays, because it does hold a stiff wrong supply | tb24: six wrong supplies of 1.2 to 5 V behind 0.37 to 4.2 Ω, and one of them at a reconnect: up to 1.94 V instead of 0.8 V and 4.29 V instead of 3.3 V, never more than the supply has, and the channel switches off every time. Also a stiff 5 V supply with 0.1 µF and 1.2 A: 1.05 V |
| Y2 | High | Nothing limited how often the supply may step. Between 1 and 4.8 V at 2 kHz R284 takes 3.85 W (2 W part) and C247 5.7 A | **Limits of use:** ripple of the supply at most 0.15 V peak to peak, single steps with two seconds between them, no supply that switches or retries again and again, also while the channel is off. Pulses of the load may repeat for ever | tb25, a new test: ripple and load pulses from 130 Hz to 90 kHz against the maker's ripple ratings, and the forbidden case. One point is above the maker's figure and judged by the heat instead: 1.2 A pulses just below 1 kHz from a supply of 0.5 Ω. To be confirmed on the first boards |
| Y3 | Medium | The path was calibrated with the bypass switch on, which is off while a bank is in use. That is 4 mΩ too much; 0.12 Ω came out 5.4 % low, 0.075 Ω 7.7 % low. No step measured the branches | Rule 16 has a step of its own for channels 1 and 2: every branch alone, two together, and those two with compensation, bypass off. `calibrate()` works out path and branches from these 14 readings at the terminal. Rules 9, 11 and 12 use them | tb09 does the whole calibration in the circuit, on a unit with other resistors, and then checks 15 settings from 0.075 to 10 Ω: the reported resistance is right within 0.1 % |
| Y4 | Medium | The table counts on 30 mV of error for setpoint and monitor together. Rule 16 checked the monitor alone; 1 % resistors can move the setpoint by 28 mV | Rule 16 corrects both at six voltages and checks in between that the error of the setpoint and the difference of the two are below 20 mV. 10 mV are left for temperature and time | tb20: all pairs of errors in steps of 5 mV within these limits: nothing is switched off, and the bound of the heat stays above the real heat. 28 mV in both is in the test as the case that the old rule let pass |
| Y5 | Medium | A supply that returns between the decision "supply lost" and the strobe, up to 1 ms, still reaches the load | Stated in rule 7 and in the report. The load gets no more than the supply gives | tb06: return 0.3 ms after the decision: 4.94 V for 0.72 ms, then the path opens |
| Y6 | Low | The grid of wishes missed the middle of the largest gaps. "Refused" in the table at 5 V does not hold for every unit | Bounds rounded up: 3.4 %, 9.7 % and 38 %. The cell now says "per unit", with the figures of three units. 0.075 Ω is promised up to 4.2 V, 0.08 Ω at 5 V | tb09, with the middle of every gap |
| Y7 | Low | The drop in ammeter mode left out the bypass switch of channels 1 and 2 | Both figures are given: 65 to 71 mV and 69 to 76 mV | tb06: channel 1 with the switch, channel 4 without |
| Y8 | Low | Old input files of tb06 with 0.2 Ω were still in the project | Removed, with every other file in `sim/netlists` and `sim/out` that the last run did not write | file dates |
| Y9 | Low | The thinner gap pad for a high R601 or R701 was missing in the hardware list | Added, with a warning that it is hardly squeezed | `mech/hardware.csv`, `mech/ENCLOSURE.md`, `mfg/ORDER.md` |

X1, X3, X5, X6, X7 and X8 are closed by the reviewer. X2 and X4 went on as Y1, Y3 and Y6.

## Eighth review: third closing check

| ID | Severity | Finding | What changed | Checked by |
|---|---|---|---|---|
| X1 | High | The least lead resistance that W2 had stated (10 mΩ and 10 mΩ per µH) still allows more than 6 V at the load: 6.20 V with 0.5 µH and 15 mΩ, 6.23 V with 0.2 µH and 12 mΩ | **Parts changed:** R284 is 0.12 Ω instead of 0.2 Ω on every channel, nearer to the best damping for short leads and for the whole tolerance range (the capacitor adds 5 to 28 mΩ). **The condition changed:** 20 mΩ and 15 mΩ per µH. The limit is stated as 1.2 times the supply voltage. The inrush into C247 rises from 18 A to about 29 A for some 40 µs (50 mΩ supply) | tb23, a new test: leads of 0.1 to 5 µH crossed with eleven loads of 0.1 to 470 µF, steps from 0 and 0.8 V, an outage, and the parts at the ends of their tolerances, 726 cases at exactly the least resistance: at most 5.69 V. 108 variations around the worst cases: at most 5.71 V. The old condition is in the test as well and gives 6.12 V |
| X2 | High | The check at the start of ammeter mode takes a single reading. A load pulse at that moment, with the monitor 28 mV low, lets a supply through that is too high: up to 3.2 V on a load that was to get 0.8 V, and 5 V with a wrong supply | **Rule 7 changed:** the setpoint stays at the start value (1.06 × U + 0.12 V) for the whole run. The regulator then holds the load whatever the program believes. With a right supply it stays out of its range, so accuracy and voltage drop are the same as before. The check for a voltage that is too high goes on during the run and uses the mean of 20 readings. U is now the highest voltage that the supply can get to | tb24: the pulses of the reviewer, 50 µs earlier and later, longer, stronger, repeated every millisecond, during a reconnect by rule 8a, with C247 and the supply's own capacitor both still at 5 V: at most 1.02 V instead of 0.8 V. All of them end in "supply too high". A supply that is turned up later is in the test too |
| X3 | Medium | Burden compensation leaves 3.5 to 18.5 mΩ of the path, not 5 to 15 mΩ. At 4.2 V and 0.066 Ω the heat counter of rule 12 can then grow even without a load | Rules 11 and 12 use the calibrated rest of the path; rule 16 measures it. A setting with compensation whose permitted current is below 0.05 A is refused. This replaces the fixed limit of 4.2 V. The two rows of the table are new | tb20: every setting from 75 to 119 mΩ, 15 units with 2.5 to 19.5 mΩ left, three errors, with no load and at the permitted current: no counter grows |
| X4 | Medium | "Within 3.2 %" held for a nominal unit only. With the nominal path in the picker a unit with 50 or 65 mΩ was up to 7.7 % off, 9.5 % with compensation | Every unit picks its branches with its own calibrated path. The table of permitted currents is the lowest figure over all units, each with its own branches. The smallest settings that every unit reaches are 0.12 Ω, and 0.075 Ω with compensation | tb09 runs rule 11 itself for 27 units and five setpoints: within 2 % up to 1 Ω, 3.3 % up to 10 Ω, 9.6 % up to 50 Ω |
| X5 | Medium | The 3 W resistor R601/R701 is 0.9 mm high and would squeeze the 1.5 mm gap pad by 37 to 50 %; the pad conducts 3.0 W/mK, not 3.5 | **Part changed:** a flat 3 W type, YAGEO PA2512FKF7T0R1E, 0.63 ± 0.25 mm high. The pad strip is cut through on both sides of it, and the first units are measured before assembly. Conductivity corrected | `mech/ENCLOSURE.md`. The real pressure on the pads needs the first case |
| X6 | Medium | tb06 switched the channel off 1 ms after a loss, which rule 7 cannot do | The test follows the rules: a loss for good with the decision from the filtered monitor and the strobe after it, and an outage of 2 ms during which the channel stays armed | tb06, with ten places of the tick and the monitor 30 mV off both ways |
| X7 | Low | The charge that returns through the channel was worked out from the supply current and left out some branches at VIN. The lag of 73 mV was the one from the VIN socket | Measured directly at the drain of Q203. Both lags are stated | tb21; "Limits to know" in `DESIGN.md` |
| X8 | Low | The report said that rule 12 acts 35 % above the limit; the test uses 3 % above the point where its counters begin to grow | Text corrected | `sim/REPORT.md` |

The reviewer confirmed V1, V3, V5, V6 and V7 as closed, and found no new fault in the board, the Gerbers, the parts list, the placement file and the case.

## First run of the eighth review: what its partial results showed

Values that X1 to X4 changed again are given above.

| ID | Severity | Finding | What changed | Checked by |
|---|---|---|---|---|
| W1 | High | C247, which V2 had added, keeps the old voltage at VIN after the supply has been unplugged or turned down. A start on a 0.8 V supply that cannot sink current then put 4.3 V on the load | **The circuit changed.** R285 (2.2 kΩ) on every channel empties C247; it takes 2.3 mA from a 5 V supply, not in the reading. **Rule 7 changed:** the user states the voltage of the supply, the DAC goes only a little above it during a start, and the channel does not run while the terminal is higher than it can be with that supply. This adds four parts, $0.01 per instrument | tb24: four starts with VIN too high, by a wrong supply or by old charge, are refused with the reason shown; the load sees at most 21 % above the stated voltage (0.97 V instead of 0.8 V), until the channel is off 4 to 7 ms later. Two starts with a supply that is 2 % high succeed. tb21: VIN is at 0.91 V one second after unplugging and at 0.17 V after two |
| W2 | Medium | With a lead of 5 µH and only 10 mΩ in all, or 3 µH and 25 mΩ, a supply step still lifts the load to 6.6 V. The limits did not say for which leads the 6 V hold | The condition is stated: supply, lead and contacts together have at least 10 mΩ, and 10 mΩ more for every µH. Test leads of up to 1.5 mm² have that. Other values of R284 and C247 would not be better: 0.2 Ω is close to the optimum | tb21: 88 cases at exactly this least resistance, 0.5 to 5 µH, damping parts at the ends of their tolerances: at most 5.85 V. A lead of 5 µH with only 10 mΩ in all, outside of the condition, is in the test as well: 6.27 V with the loads tried there. **Replaced by X1**: 0.12 Ω, another condition and a wider test |
| W3 | Medium | The table of permitted load currents held for a path of 56.5 mΩ only, not for units with 50 or 65 mΩ, and not with burden compensation | Rule 11 picks the branches with the nominal path on every unit. The table is the lowest limit over paths of 50 to 65 mΩ, with two rows of its own for burden compensation. Compensation with a bank is only for settings below 0.112 Ω and up to 4.2 V | tb20 runs every milliohm from 0.1 to 10 Ω at four setpoints, three errors and three paths, and every setting with compensation: nothing is switched off |

The same results confirmed the copper against the netlist, the paste openings against the drill holes and the room above the capacitors in the case.

## Seventh review: second closing check

Where a value changed again after the eighth review, the present one is given above.

| ID | Severity | Finding | What changed | Checked by |
|---|---|---|---|---|
| V1 | Blocking | Pulses of 9 A and 89 ns, once per microsecond, raise no event flag and leave steady readings. Rule 12 with its peak of 6.5 A then let a 2 W resistor carry 2.2 W for ever | Rule 12 assumes no peak at all any more. The highest voltage over the bank is always the whole setpoint plus 30 mV, shared between bank and path, in every millisecond, with or without a flag. The picker of rule 11 and the published limits use the same bound. R601/R701 (0.1 Ω) are now 3 W parts and R602/R702 (0.2 Ω) 2 W parts, so that low settings keep a useful current. `DESIGN.md`, rule 12; `sim/fw_rules.py` | tb20: the load of the reviewer at 0.43, 0.249 and 0.3 Ω ends by "branch power". Five banks, pulses of 25 to 400 ns from a switch of 20 mΩ, with 0 to 1 µH of lead: the bound is never below the real power |
| V2 | High | A supply that steps, or drops out for a moment and returns, lifts the load to as much as 8.4 V before firmware can act. A restriction for the user does not cover an accident | **The circuit changed.** C247 (220 µF, polymer, 25 V) with R284 (0.2 Ω, 2 W) from VIN to ground on every channel takes up the energy of the lead. The old restrictions of rule 7 (disarm before every step, at most 1 V per millisecond) are gone; disarming before work on the leads is a recommendation. This adds eight parts; with the stronger resistors of V1 it costs $2.21 more per instrument | tb21: 78 combinations of lead (0.5 to 5 µH), supply (10 and 50 mΩ), load (0.1 to 470 µF, 200 nA to 0.5 A), step or outage (0.02 to 1 ms) and part tolerances: the output stays below 5.93 V, limit 6 V. Side effects are in tb06, tb16 and tb24 and in "Limits to know": inrush of 18 A when a supply is plugged in, and a lost supply shows later at light loads. R284 is 0.12 Ω since X1, with new figures there |
| V3 | Medium | The row "0.1 to 0.5 Ω, 1 A" held settings that switch off under a steady 1 A | The table is the lowest limit over every milliohm of each row, calculated with the branch set that rule 11 picks there, 30 mV of error in the unlucky direction, branches 1 % high and 2 % to spare. 19 rows; the host shows the limit of the set in use | tb20 reads the table out of `DESIGN.md` and runs every milliohm from 0.1 to 10 Ω at four setpoints and three errors for 150 s each: nothing is switched off. Nine loads with exactly the printed mean run in the circuit |
| V4 | Medium | The slow ramp test left out the loads close to the current that their capacitors give back, and mixed overshoot with lag | 13 downward loads around that point, up to 470 µF and 0.5 A. Overshoot, lag and returned charge are judged separately and stated in "Limits to know" | tb21: no overshoot, 73 mV of lag, at most 24 µC back through the channel. C247 itself returns 0.4 mC from 5 to 3.3 V |
| V5 | Medium | The wider timing band moved only the clock threshold and left out two of the nine transfers | Clock and data thresholds now move independently on all nine transfers, half-clock hop and MCU return included. `DESIGN.md` and `PCB_CHECKS.md` print the negative margins of the wider bands and call the margins conditional. No resistor changed | tb22 gives the reviewer's table to the last digit. 1.35 to 1.95 V: at least 0.66 ns of hold and 2.1 ns of set-up time. 1.15 to 2.15 V: down to −0.46 and −1.7 ns. The pattern test of rule 13 decides on every unit, cold and warm |
| V6 | Medium | The pattern test for the logic inputs ran with the channels off, where the thresholds are zero | Rule 13 has three parts. The one for the logic inputs first sets all channels to 3.3 V, waits for the monitors and then drives two complementary patterns and a different word per channel. `mfg/ORDER.md`, section 4, says the same | tb13: with the channel on at 3.3 V all bits are right; with it off the input is 2.5 mV from the threshold, less than the offset of the comparator |
| V7 | Low | Report texts mixed the groups of tb12, printed an old constant and called a permitted load an overload | The report picks results by the name of their group, prints figures from the present files only, and separates estimated from real overload | `sim/REPORT.md`, generated again |

## Sixth review: closing check before the order

Where a value changed again after the seventh review, the present one is given above.

| ID | Severity | Finding | What changed | Checked by |
|---|---|---|---|---|
| U1 | Blocking | An overload exactly in step with the samples gives perfectly steady readings. Rule 12 then assumed a peak of only 1.4 A and let a 2 W resistor carry 2.25 W for ever | There is no easier case for steady readings any more. The first correction, a fixed peak of 6.5 A, was still too low (V1). `DESIGN.md`, rule 12; `sim/fw_rules.py` | tb20: both loads of the reviewer (3.1 A and 3.6 A at 100 kHz) end by "branch power". Fifteen overloads from 20 kHz to 1 MHz on the 0.39, 0.75 and 1.5 Ω branches and on the set that rule 11 picks for 0.75 Ω, at ten places of CNV each: the bound is never below the real power |
| U2 | High | A fast step of the supply at VIN with the channel armed leaves a 5 V load above 6 V for milliseconds; the test ended before that showed | The first answer was a restriction for the user in rule 7. It was never approved and is replaced by the damping parts at VIN (V2) | tb21 follows each step until the load has recovered, up to 9 ms, and judges the voltage at the load |
| U3 | High | The data line of the last converter (SDO4) had no series resistor and rang back through the threshold after the test had called the bit valid | R838, 47 Ω, at the output of U810. R835 is now 2.7 kΩ. The test scores the last crossing for both edges and both driver strengths | tb22: the line settles in 4.1 ns instead of 14.5 ns, and 2.1 ns of set-up time are left with the slowest clock-to-data time and the worst clock difference |
| U4 | Medium | A load just inside the published limits was switched off after minutes | The table is calculated with 30 mV of error in the unlucky direction and rounded down. It sampled single resistances only; V3 renewed it for whole rows | see V3 |
| U5 | Medium | The line extraction counted vias that do not exist and split gaps in the ground; the band of thresholds from 1.35 to 1.95 V is an assumption | One transition per real layer change, vertices on one layer joined, gaps measured along the whole line, RCLK's part on the inner layer taken against its own neighbours. `DESIGN.md` calls the band an assumption, gives the result for wider bands, and rule 13 has a pattern test for every unit, cold and warm | see V5. `PCB_CHECKS.md`, section 5 |
| U6 | Medium | An open via sat in the solder paste of the SWD header | The via moved out of paste and mask opening | All 2,815 holes compared with the exported paste and mask layers: none under paste, and only the nine of U1101 in a mask opening |
| U7 | Medium | A header window at the limits of its tolerance could reject the gauge body | Windows 16.8 × 6.4 mm (before 16.4 × 6.2 mm), and a note that asks for a through gauge after finishing | `mech/checks`: the gauge body has 0.31 mm to spare, and 0.14 mm with an opening 0.1 mm too small and 0.1 mm off its place |
| U8 | Low | The pads on the bank resistors are squeezed more than those on the transistors | The table in `mech/ENCLOSURE.md` gives both gaps: 1.30 mm (13 %) at the transistors, 1.15 mm (23 %) at the resistors | table compared with the models; marks in all six pads on the first unit |
| U9 | Low | Summaries mixed old and new figures, and tb12 counted a 15 V case with the 5 V ports | Figures renewed from the present files. tb12 has a list of its own for a 15 V supply that sinks slowly | tb12, tb20, tb21, tb22 |

## Fifth review: board, manufacturing files and case

Where a value changed again after the sixth review, the present one is given above.

| ID | Severity | Finding | What changed | Checked by |
|---|---|---|---|---|
| T1 | Blocking | A load that switches in step with the samples hides its current, and a 1 W resistor of the battery bank stayed at 1.32 W for ever | Rule 12 no longer uses the current samples for the heat. It works out an upper bound for any waveform from the mean voltage over the bank, which hardware filters before it is sampled. The parts for 0.39, 0.75, 3.3, 6.2, 12, 24 and 100 Ω are now 2 W types, and rule 11 picks the branches with the easiest life. `DESIGN.md` lists the load current that every resistance carries for ever | tb20: both loads of the reviewer and 17 other ones from 20 kHz to 1 MHz at ten places of CNV: the bound is at least 106 % of the real power. Load A now takes 63 % of the rating and load B 36 % and is left alone. Loads over the rating end with at most 0.34 J per watt above it |
| T2 | High | A step at VIN can lift both inputs of the fast reverse detector above the range in which its maker describes the output | The circuit stays. The excursion is stated in `DESIGN.md` (at most 0.42 V above the supply, 0.5 V is the absolute limit, up to 0.4 ms) and both possible wrong answers are part of the test, with reversals laid over them | tb21: with the detector silent or reporting wrongly, steps with 0.5 and 1.5 µH, and the load feeding back 3 A after 5, 20 and 60 µs or turning into a 5.5 V source: at most 20.7 µC and 3.2 A go back, VIN stays below 20.4 V (30 V transistors). The slower detector U208D ends every case |
| T3 | Medium | The protection task counted readings that the host rejects | One mask for both, carried across the borders of the milliseconds. Fewer than 50 good frames of 100 for 50 ms switch the channel off | tb20: 49 and 50 frames, 49 and 50 ms, flags and range changes in every frame, short rows; the mask in pieces of 1 to 160 frames equals the mask of the whole stream |
| T4 | Medium | Clock and data lines crossed gaps in the layer below them | ADC_SCK and CNV rerouted over ground (80 % and 85 % of the length, longest gap 3.5 mm). The new test then showed ringing on all three clocks and too little hold time in the data chain. Added: resistor, 100 pF and resistor at each clock buffer (R1127 to R1129, C1113 to C1115) and seven resistors at the data outputs (R832 to R837, R966) | tb22, new: the lines of the saved board as they are. One clean edge at every input; at least 0.58 ns of hold and 2.4 ns of set-up time from register to register and into the MCU. `PCB_CHECKS.md`, section 5 |
| T5 | Medium | Nine open vias in the ground pad of the MCU | Request to fill and cap them, or written acceptance and an X-ray of the first joint, in the board's order file and in `mfg/ORDER.md` | needs the fab |
| T6 | Medium | The front standoffs could scratch through the solder mask into ground copper | Both outer layers are clear to 4.1 mm around H1 to H4. The standoffs reach to 3.2 mm | DRC, `PCB_CHECKS.md` |
| T7 | Medium | The text on the gap pads named the wrong parts | Table with places and parts in `mech/ENCLOSURE.md`; compression stated for the model (13 %) and for real parts (20 to 27 %) | table compared with the board file; marks in the pads on the first unit |
| T8 | Medium | A square plug body of the largest size did not pass the corners of the USB openings | Openings 14.0 × 8.0 mm with 2.0 mm radius. Cutter sizes for the openings are in the notes | `mech/checks`: gauge bodies pass with 0.28 mm (USB-C) and 0.11 mm (header cable) to spare |
| T9 | Low | The pause for calibration contradicted itself | Rule 16 allows the current of the fixture up to the moment it is taken away and says which readings count | text of rule 16 |
| T10 | Low | Two worst cases in the summaries left out harder rows | Both are named now, with test and stimulus (below, S1 and S6, and in `DESIGN.md` and `sim/REPORT.md`) | tb12, tb20, tb21 |

## Closing check of the fourth review

The reviewer reran 430 checks on the corrected schematic, confirmed four of the eleven findings as closed and found ten further points. All ten are corrected.

| ID | Severity | Finding | What changed | Checked by |
|---|---|---|---|---|
| S1 | High | Unplugged from a port that only gave 5 V, the clamp of the converter reference had no supply | U814 and its gate pull-up have their own supply: +12VA or +5VA through D802, held by C836 (22 µF) | tb12: every start and unplug case, also with 5 V only: the reference stays within 80 mV of +5VA when the plug is pulled, and within 103 mV when a 15 V supply fades over 100 to 300 ms at 0 °C (300 mV allowed) |
| S2 | High | The trip point of the fast reverse detector moved with temperature and rail tolerance and could show reverse current under a normal load | New bias network at both inputs of U214, with equal source resistances | tb21: trips at 38.5 to 98.7 mV over 0.8 to 5 V, 0 to 60 °C, a leaky or cold clamp and both rail tolerances. At rest at least 30 mV remain on the safe side |
| S3 | High | The test of the event stretcher left out most of the load of the REV_N line; a 75 ns event could be missed | C240 220 pF and R290 330 kΩ. The test carries the real loads at both comparators | tb19: 0 of 1,680 events lost in seven corners from 0 to 60 °C, and 0 of 480 pairs that follow each other after 12 or 25 µs |
| S4 | Blocking | The energy rule squared an averaged current and let a 1 W resistor carry 1.39 W for ever | The rule sums the power of each branch on every 10 µs frame and averages after that | tb20: the reviewer's own load, over every phase of the tick, ends in time; at most 1.36 J per watt of rating in any fault |
| S5 | Blocking | The collapse rule compared a filtered voltage with an unfiltered estimate and switched off a healthy 0.6 W load | The estimated drop passes through the same two filter time constants as the voltage monitor | tb20: the reviewer's own load runs on in every phase, with all other permitted loads |
| S6 | Medium | Start, running, loss of the supply and reconnecting were tested apart from each other | One state machine (rules 7 and 8a), with a separate control word for each state | tb24, tb21 in closed loop: a returning supply meets an open path (less than 0.01 mA at the output, at most 5.3 mA into the channel; C247 charges beside it), a start without a supply latches off, reconnecting after a 3 A pulse of 3 µs draws at most 2.72 A in tb21 (0.8 V, 1 mA) and 2.99 A in the closed loop of tb24 (3.3 V, 1 mA) |
| S7 | Medium | The margin with a weak charger vanished at normal tolerances | The supervisor trips +12VA at 10.40 V instead of 10.78 V. The supported envelope is stated: a 15 V charger within its tolerance and up to 0.25 Ω of cable, both ways | tb12: 24.5 mV left at the comparator with a regulator that needs 2.5 V and the earliest trip; below that one clean shut-off |
| S8 | Medium | The protection rules counted frames that the host rejects | Both use one validity mask: range pattern, both end points of the converter, neighbouring ranges and flags | tb20: without valid frames the output is off after 48 ms |
| S9 | Medium | The calibration steps still gave two output states for ranges 2 to 5 | Rule 16 separates readings at the terminal from isolated ones | text of rules 16 and 17; tb14 |
| S10 | Low | The overview quoted older results | `DESIGN.md` renewed from the present result files | – |

After the closing check the board was laid out. Two changes to the schematic came with it: the LM339 is now TI's LM339DR (the ST version is marked "not for new designs"; same limits and same model), and all footprints are project copies with 0.15 mm silkscreen lines. See `PCB_CHECKS.md`.

## Fourth review

Where a value changed again after the closing check, the present one is given.


| ID | Severity | Finding | What changed | Checked by |
|---|---|---|---|---|
| Q1 | Blocking | At 0.8 V and 200 nA the bias of the fast reverse detector charged the external supply and the load, up to 1.08 V | The detector's inputs are coupled through C244 and C245; R295 biases one of them with about 10 µA instead of 100 µA. The remaining loads on VREG take more than that at every voltage | tb21: with a supply that cannot sink and 200 nA of load, direct and with the bank bypassed, nominal and worst corner, the supply always has to **deliver** current (55 µA at 0.8 V in the worst corner), and VIN never rises above its setting |
| Q2 | Blocking | The restart rule (VMON below 75 % of the setpoint) switched off valid battery emulations | Rules 9 and 12 are new. The regulator is judged by VMON plus the known drops of bank and shunts, a short at the terminal by its own limit, and every branch by the energy above 90 % of its rating. `sim/fw_rules.py` is the reference program | tb20: 5 V behind 100 Ω into 100 Ω, 470 µF through 220 Ω from 0 V, low setpoints, pulses and all twelve branches run on. Shorts behind 3.3, 6.2 and 12 Ω end after 0.13 to 0.34 s, at most 1.36 J per watt of rating, also with a stalled program or without usable samples |
| Q3 | High | The inputs of U214 could leave their supply range at a live step or while the rails fall | D214 clamps both inputs to +5VA behind 10 kΩ; C244 and C245 carry the fast part | tb21: steps of 0 or 0.8 to 5 V with 0 to 1.5 µH and 10 or 100 µF: at most 5.42 V (5.5 V allowed). +5VA falling first: at most 337 mV above it (500 mV allowed) |
| Q4 | High | SCL and SDA of the MCU stood above their supply during a cold start | The pull-ups stay on +3V3A, D1103 clamps both lines to the MCU rail | tb12: at most 131 mV above the rail, 224 mV at 0 °C, over every start and unplug case; DAC side at most 1 mV above +5VA |
| Q5 | High | The comparator that discharges the converter reference worked above its input range during an unplug | Both inputs are divided by about three (R825, R831, R826, R827) with the same trip ratio | tb12: the reference stays within 70 mV of +5VA, 80 mV at 0 °C, when the plug is pulled, and within 103 mV when the supply fades slowly, with a comparator model that has the data-sheet input range |
| Q6 | High | A lost supply cannot always be seen in VMON, although the rule relied on it | Rule 7 is new. The user arms the mode with the supply connected, a missing supply at the start latches off, a terminal below 0.60 V for 3 ms means "lost", and the leads are changed only after disarming. The limits are stated: 3 to 45 ms at ordinary loads, up to 0.76 s at 200 nA | tb24: seven losses, five load insertions that must not count as one, four starts. A lead that comes back after the control word finds an open path (less than 1 mA) |
| Q7 | High | Pulses near 75 ns could stay below the stretcher, and a wrong reading after an event could be accepted | 220 pF and 330 kΩ in the stretcher (S3); rule 14 also rejects a reading when one of the five before it carries a flag | tb19: 1,680 events in seven corners, none lost. tb17: 56 cases, accepted readings within 1.8 % of the current, at most 12 readings lost per event |
| Q8 | Medium | The guaranteed range of +12VA was narrower than claimed | The budget is 120 mA, the sum of all data-sheet maxima 101 mA. The regulator is an L78M12 (500 mA) and dissipates at most 0.62 W. The behaviour with a weak charger is documented | tb12: 14.25 V behind 0.25 Ω gives 11.07 V at full load, above the trip point; below that a single clean shut-off |
| Q9 | Medium | PG_N rises too slowly for the enable input of U1103 | Schmitt gate U1105 between the latch and the enable pins | tb12: single, monotonic edge; the clock buffer is off within 1 µs of a bad rail |
| Q10 | Medium | The procedure for reading the zero again could not be done as written | Calibration is a defined state (CAL), with a coordinated pause of the common clocks. The isolated zeros of range 1 are stored at 0.8 V and 5 V, and only their change is added (rules 16 and 17) | tb14 follows exactly these steps: at 200 nA 99 % of the units stay within 34.4 nA after 10 K without a new reading, all within 19.2 nA with one |
| Q11 | Low | Texts and tests disagreed with the circuit | R249 is described as a series resistor. P3 below gives the power per part. tb08 takes the bleeders from the export, tb14 uses 8.5 mΩ for the FET, the supply figures are 81.5 µF and 5.29 A | tb08, tb12, tb14, tb18 |

The review confirmed the approved removals as documented trade-offs. Its open remark on the push of 2 µs at the output buffer while the supervisor wakes up is answered by tb12: +12VA is at most 3.5 V then, below the 3.9 V the gate drivers need.

## Third review

| ID | Severity | Finding | What changed | Checked by |
|---|---|---|---|---|
| P1 | Blocking | A restart at 0.8 V after 5 V peaked at 2.1 V with only 100 pF at the output | R266 (22 kΩ) holds the pass gate down until the channel is ready, and C246 (2.2 nF) at VOUT takes the gate charge of the output pair | tb17: at most 0.800 V with 10 ms off and 1.05 V with only 1 ms off, for loads from 10 pF to 470 µF |
| P2 | Blocking | A 5 V reverse source lifted a 0.8 V supply that cannot sink by 0.6 V | Second, faster reverse trip U214A compares VSNS and VREG directly and opens the ranges and the ammeter pair | tb08 with a supply that takes no current and 1, 10 and 100 µF: at most 0.024 µC reach the supply and its terminal rises by no more than 20 mV. Peaks 1.9 to 3.0 A, 7.6 A with 10 mΩ on both sides |
| P3 | High | The 1.5 Ω branch could take 2.3 W in a 2 W part | Two 0.75 Ω, 2 W parts in series (R605, R639) | tb18: at the highest current limit each of the two parts takes 1.37 W (2 W rating); a short at 2.02 V, the worst voltage, 1.19 W each |
| P4 | Blocking | The drop timer switched off valid loads behind the 100 Ω branch | The timer is gone (approved removal). Firmware ends a short behind the 3.3, 6.2 and 12 Ω branches; ordinary loads run for ever | tb18: 24, 47, 100 and 220 Ω carry a shorted output for ever. 3.3, 6.2 and 12 Ω would take 2.6, 1.9 and 1.0 J in 0.5 s; since the fourth review firmware ends such a short by the energy, after 0.13 to 0.34 s (Q2, tb20) |
| P5 | High | Cold unplug at ordinary tolerances: +3V3A 304 mV above +5VA | R1225 150 Ω. The test limit is 300 mV at every temperature, with capacitor tolerances | tb12: at most 188 mV at 27 °C and 209 mV at 0 °C, with +5VA capacitors 20 % low and +3V3A capacitors 10 % high |
| P6 | High | A supply plugged in late, or a live step, bypasses the soft start (60 A) | The hardware check was drawn, tested and then removed with the user's approval. Firmware opens the path when the supply is lost (now rule 7, see Q6). Contact bounce and live steps stay possible | tb06: peak 48 A for a live step from 0.8 to 5 V with a stiff supply, 22 A with 0.5 µH of lead; after a supply loss and return the path is open and the output moves by 1.7 mV. The AON7544 allows pulses of 120 A |
| P7 | High | 32 mA in pins of the mode switch at a fast turn-off | 1.5 kΩ at U211 pins 2 and 12 (R2107, R293) and in the line of pin 15 (R2108), 1 kΩ in SRC_EN and AMM_EN (R2109, R2110) | tb16 with probes in all ten signal pins: at most 8.2 mA averaged over 20 ns, in the change from source to ammeter in one step, which the firmware rules forbid; 3.4 mA in allowed changes. The limit is 10 mA |
| P8 | High | The event bit was read and erased by the same edge | No clock at all: a stretcher (D211, R290, C240) and a Schmitt gate (U204F) per channel hold EVT for more than one sample. The host also drops the reading before a flag | tb19: 960 events of 75 ns, 200 ns and 5 µs in four corners, none lost (values changed again, see Q7) |
| P9 | Medium | The fault line also reports limiting, so firmware would interrupt healthy charging | Firmware rule 9: a low level counts as shut off only after 10 ms in a row, or when VMON shows it | tb16: with 1000 µF the latch stays quiet |
| P10 | Medium | Calibration needed a state that the table did not allow | The state is defined (rule 16): regulator on, output switch off | tb05: zero read with the output switch off and with an open output agree within 45 µV, less than one step |
| P11 | Medium | +12VA could need more than its regulator guarantees | L78M12 (500 mA) directly from the 15 V input | tb12: 102 mA with every IC at its data-sheet maximum and all control lines on; at most 0.62 W in the regulator (see Q8) |
| P12 | Medium | The converters were clocked below their lowest supply voltage | R1218 3.57 kΩ: the supervisor acts at 4.71 V | tb12: clocks stop with no delay when a rail goes bad; +5VA is 5.0 V then after unplugging at full load |

Its remarks on wording and on the tests (range of the restart loads, charge measured at the capacitor instead of at its series resistance, probes, trip level of the interlock) are taken over in `DESIGN.md` and in the tests.

## Approved removals

The user asked which parts could go and approved the list on 22 December 2026. **These are decisions, not oversights.**

| Removed | What does the job now | What is given up |
|---|---|---|
| 15.5 V boost converter | +12VA comes straight from the 15 V input | The channels need a charger with the 15 V profile |
| VIN check with its comparator (P6) | Firmware watches VMON | Contact bounce and live steps of the supply pass a short current pulse |
| ESR drop timer (N8, P4) | Firmware rule 12 (energy per branch) and the watchdog | The protection depends on firmware |
| Event flip-flops (N7, P8) | Pulse stretcher with a Schmitt gate | The flag stays high for up to 10 samples |
| Restart counter | Firmware counts | – |
| Temperature sensor | Die temperature of the MCU | It is farther from the shunts |
| Hysteresis of the logic inputs | – | Single wrong samples at slow or noisy edges |
| VBUS monitor | The PD sink reports its contract over I2C | – |
| PCA9306 bus isolator (R8) | Two BSS138 | – |
| Pull-downs at the ESR gates and on the MCU side, common fault line, one USB-C type for both ports, resistor arrays, merged values | – | Nothing measurable |

Tried and not adopted: a diode alone instead of the reference clamp U814. The diodes with a low enough drop leak too much when hot. The clamp stays.

Kept: the fast reverse trip, the overload latch, the interlock, both source FETs, all 12 resistance steps in both banks, both LEDs per channel and separate 3.3 V rails.

## Second review

| ID | Severity | Finding | What changed | Checked by |
|---|---|---|---|---|
| N1 | Blocking | After 5 V, a restart at 0.8 V put 4.7 V on the next load: the channel's own capacitors kept their charge | Interlock U213A keeps the output pair open until the voltage inside is within 6 % of the setpoint. The bleeder (150 Ω) now works on VREG and in every state except ammeter mode with the output on. Firmware waits 10 ms, the interlock is the safety net. | tb17: at most 0.809 V with 1 µF and 0.789 V with 10 µF even after 1 ms. 1.06 V for 25.4 µs with only the internal 22 nF. |
| N2 | Blocking | After the reverse trip the 1 kΩ path kept charging the supply at VIN, up to 4.59 V | The reverse trip also turns the ammeter pair off (Q218, Q219). U213B keeps it off as long as VREG is above VIN. | tb08: 11.6 µC reach VIN in the first microseconds, about 0.12 V on 100 µF, and 0.428 nC in the next 60 ms. The review suggested 10 µC. Peak with 10 mΩ on both sides 49.4 A, cut off after 1.12 µs. |
| N3 | Blocking | The 12 V control return lifts an MCU pin 1.1 V above its supply on unplugging | Q802 (2N7002) with R815, R816: the pin can only be pulled down. The signal is inverted. | tb12 with the control register driving a one: 0.146 mV above the MCU rail (300 mV allowed) |
| N4 | High | At 0 °C the converter reference stays 323 mV above the supply on unplugging; the data line can drive the MCU early | Comparator U814 with Q801 and R829 discharges the reference as soon as +5VA falls. U1104 on the MCU supply buffers the data line; its input stands 5.5 V without supply. | tb12 at 0 °C: 39.6 mV (300 mV allowed) |
| N5 | High | 5 V logic at an unpowered instrument exceeds the comparators' input rating | LM339 instead of AiP3208: 36 V on the inputs, no diode to the supply | tb13: 5 V on 16 inputs, 5.02 nA into each, no rail rises |
| N6 | High | The fast range comparator's input exceeds its supply when RUN falls | R229 goes to ground, D213 clamps both inputs to +5VA | tb17: 296 mV above a falling +5VA at 0 °C (500 mV allowed) |
| N7 | High | A reverse pulse between two samples leaves equal range tags and one wrong reading | One event flag per channel, sent with every frame through U813 (now a stretcher, see P8). The host drops flagged readings, the one before and the next two. | tb17: 40 cases with the converter's sampling switch, no event missed, accepted readings within 0.146 %. With the old rule readings 3195 % off were accepted. |
| N8 | High | A short behind one ESR branch overheats it below the current limit | Was a hardware timer; removed after P4 with the user's approval. Firmware ends it by the energy in the branch (rule 12, now Q2) | tb16, tb18: 6.2 Ω at 5 V takes 3.9 W for 0.5 s, which is 1.95 J in a 1 W part. The pulse rating of the fitted resistor must be confirmed with its maker. |
| N9 | High | A source short retries for ever; an old control word survives a supply dip | Firmware counts the restarts (rule 9; the hardware counter was an approved removal). A dead short in source mode is retried at 0.29 A (5 V) or 0.58 A (3.3 V) on average until then. Q1101 and Q1102 keep ANA_PG low after a dip until MC_OE has been low. Each channel has its own fault line in the frame. | tb16: 0.09 to 0.12 W in the pass stage while it retries, output below 5 % of the setpoint. At 0.8 V, and in ammeter mode at every voltage, the latch opens the output within 45 ms. tb12: drivers stay off after a 15 ms dip until re-armed. |
| N10 | High | Gate and select lines load the 12 V registers with more than 10 mA | 2.7 kΩ in every ESR gate line and 1.5 kΩ at the switch pins of U211 (see P7) | tb16: at most 4.97 mA from a register and 3.4 mA in a pin of U211 in allowed changes of mode. ESR gates 4.82 mA at most. |
| N11 | Medium | Power test with wrong capacitances; 5 A in the fast 5 to 15 V step | The test now adds up every rail capacitor from the schematic. The current stays as the review measured it. USB-PD allows a sink 100 µF at that moment and makes the source charge it; the instrument has 81.5 µF in the present schematic (71.5 µF then). No circuit change. | tb12: 5.29 A at 30 mV/µs, 0.75 A with a typical charger. Listed in DESIGN under "Limits to know". |
| N12 | Medium | Protection diode modelled too well; calibration without rounding | The model has the fitted diode's capacitance. Every calibration and reading is rounded and has its own linearity error. Budget at 200 nA: ±40 nA. | tb14: 33.5 nA for 99 % of units after 10 K, 18.9 nA for all units if firmware reads the zero again. Leakage stays an assumption, see R13. |
| N13 | Medium | The voltage monitor stays connected to a driven output | Kept on purpose, so that firmware sees a driven terminal. R249 (1 MΩ) limits the current to 4.4 µA; note 3 of the OPA4991 ratings allows 10 mA into an input. | tb08: no rail rises above 23.6 mV |
| N14 | High | An ESR setting is right only for the pulse size it was made for | The control bit LOCK holds range 5 (Q210 at the reset of the range register). DESIGN makes it a rule while a bank is in use. | tb09: 150 mΩ set, 1 to 100 mA: 151 mΩ with LOCK, 572 mΩ without |

The second review also rated 15 items of the first one as partly closed. What closed them:

| Item | Closed by |
|---|---|
| R1 | N2 |
| R2 | N13 (answered, not changed) |
| R3 | N10 |
| R6 | N8, N9 |
| R7, R26 | N3, N4 |
| R9, R10 | N7. The MCU side stays open. |
| R12 | DESIGN names the current limit as 1.26 to 1.38 A. With the FETs at their limits for only 4.5 V of gate drive it would be 1.24 A, still above 1.2 A. The fitted gate drive is 7 V. |
| R13 | N12. The leakage itself stays open. |
| R14 | N14 |
| R15 | N11 |
| R18 | tb12 now counts every IC: 63.8 mA at the data-sheet maximum. The regulator is now an L78M12 for 500 mA (P11). Gates and amplifiers work from 11 V up. |
| R22 | N5 |
| R24 | Not simulated: the USB interface of the MCU itself. The diode path is covered in tb12. |

The review's remarks on firmware (word order, inverted return, test pattern, truth table of the states, DAC settings, phase of CNV, valid range patterns, calibration of ranges 2 to 5) are in the firmware rules of `DESIGN.md`.

## First review: blocking

| ID | Finding | What changed | Checked by |
|---|---|---|---|
| R1 | Ammeter mode returns amperes into VIN until the range changes | Comparator U208D trips when INA falls below 0.10 V, which is 1.8 to 2.2 mV of reversed shunt voltage. REV_N disables both gate drivers directly, without clock or firmware. Since the second review the ammeter pair opens as well (N2). | tb08: cut off after at most 1.59 µs. Peak 18.5 A at 0.8 V VIN and 5 V applied. Same result with RCLK stopped. |
| R2 | VOUT stays connected to the sense circuit when off or unpowered | Output pair Q213/Q214, back to back, outside every sense tap and the ESR bank. Controlled by OUT_EN and the overload latch; off without power (R270). | tb08: 3.28 nA when off. Unpowered 4.4 µA, and +12VA rises to 23.6 mV with all four outputs driven. The test now uses real rail loads instead of the 1.5 kΩ the review objected to. |
| R3 | The analog switch discharges power gates with 100 mA | Q216 and Q217 (BSS138) connect the amplifier to the gates. U211 carries signals only. | tb16: at most 2.93 mA in any pin of U211 at every change of mode. Its limit is 10 mA. |
| R4 | Socket footprint cannot take the part | Project footprint with two 2.0 mm holes 15.7 mm apart | Compared with the maker's drawing. The 12 mm body width is an assumption; check with a sample. |

## First review: high

| ID | Finding | What changed | Checked by |
|---|---|---|---|
| R5 | Crystal is a 10 pF type, the MCU wants 6 to 9 pF | XL2EL89CKI-111YLC-32M, 8 pF, 40 Ω, same land pattern | Data sheets. Tune the internal capacitors on the board. |
| R6 | A lasting overload is never switched off | Latch U212C with C239: when the limiter is active for 7 to 45 ms, the output pair opens until firmware resets it. The review suggested about 1 ms; that would trip on loads with a large capacitor. | tb16: at most 42 mJ in the pass stage. 1000 µF at 5 V still starts, 2200 µF trips. Hot SOA must be confirmed on the board. |
| R7 | MCU pins driven before VDD | VBUS_MON is gone (approved removal). U1207 is enabled by +3V3. U1208 supervises +12VA, +5VA and +3V3A; its outputs pull up to +3V3. | tb12: all plug and unplug cases; no MCU pin more than 21 mV above the MCU rail (limit 300 mV). |
| R8 | Host-only operation drives the dead DAC bus | Q803 and Q804 (BSS138, gates at +3V3A) separate the DAC bus; without the analog rails they are off | tb12: DAC side at most 0.6 mV above +5VA in every plug and unplug case. |
| R9 | No valid proof of 100 kSPS | SPI mode 0 at 12.8 MHz, first clock 1 µs after CNV, CNV high until the last bit. U1103 (74LVC244A) drives the clocks and switches off with the analog rails. **Open in part:** MCU timing, DMA and USB load. | tb10: margins from data-sheet limits with the 104-bit frame are 147 ns, 875 ns, 10.1 ns and 13.4 ns. The rest needs a development kit. |
| R10 | A range change during sampling gives a wrong range tag | Host rule: a reading counts only if the readings before and after it have the same range. The second review showed that this is not enough: see N7 for the event flags. | tb03: 13 steps with 40 positions of CNV each. Accepted readings are within 5 %, at most 5 are lost per step. |
| R11 | One MCU pin feeds four 1.5 kΩ resistors | DNSTB now comes from U1103, rated 24 mA | Data sheet; 8.8 mA needed |
| R12 | Current limit range was computed with one fixed resistance | tb14 draws every shunt and FET resistance separately, at the real gate voltage and temperature | tb14: 1.26 to 1.38 A. The largest range lets 1.2 A pass at every tolerance. |
| R13 | 200 nA accuracy assumes leakage that no data sheet guarantees | tb14 now uses the converter's specified ±2.5 LSB, quantised codes and calibration readings, and 0.1 to 10 nA leakage at 5 V doubling every 10 K. **Open in part:** this leakage is an assumption. | tb14: 2.88 % at 200 nA after calibration, 17 % after a further 10 K. Said openly in DESIGN and REPORT; first thing to measure. |
| R14 | Emulated resistance is not what the terminal sees | The setting now means the total resistance at the terminal, and firmware subtracts the fixed part. R244 is 787 kΩ. DESIGN says which settings suit fast pulses. | tb09: static within 2.7 mΩ up to 1 Ω and within 0.08 % above. Pulses within 4.9 mV of I × R. Stable with 30, 100 and 220 Ω into 470 µF over eight time constants. |
| R15 | 2 A contract has no margin | The sink asks for 15 V, 3 A (R1206 22.6 kΩ). Slower soft switch. | tb12: 2.08 A at 15 V, 2.19 A at 14.25 V. Plug-in peak 1.25 A. |
| R16 | Shared offset loaded far more than tested | Each channel has its own offset buffer (second half of U205) | tb10: four complete channels together. Three jump to 1.2 A, the quiet one moves by 0.002 nA at 200 nA. |
| R25 | Bank rule allows overloading single resistors | 47 Ω is now a 1 W part, 100 Ω a 2 W part. 220 Ω cannot exceed 0.11 W at 5 V. | The 1 W rule for the whole bank now protects every branch |
| R26 | +3V3A above +5VA after unplugging | Schottky diode D1206 between them, bleeders R1224 to R1226. Own addition: D1207 to the MCU rail. | tb12: see P5 |

## First review: medium and low

| ID | Finding | What changed | Checked by |
|---|---|---|---|
| R17 | Code zero does not detect reverse current | Threshold is code 1600 (zero current is 3200) | tb08: at most 271 while current flows backwards |
| R18 | Boost and +12VA regulator margin | The boost is gone (approved removal). An L78M12, rated for 500 mA, makes +12VA from the 15 V input; with every IC at its maximum the rail carries 63.8 mA. | tb12 |
| R19 | Button land pattern | TS-1187A button with its own footprint | Package drawing |
| R20 | Stock | **Open.** MCU: no stock at three sources. For 100 units two more parts are short. The parts list names the LX suffix. No substitute was chosen; that is the user's decision. | `mfg/bom/BOM.md` |
| R21 | Start-up hold: wrong description, common-mode range | R262/R275 divide RUN to 7.6 V at the comparator input. DESIGN corrected. | tb15 |
| R22 | Logic input tests used ideal rails | Series resistors 100 kΩ; clamp arrays are not tied to a supply; LM339 inputs since the second review (N5). Tests use real rail loads with 1, 4 and 16 driven inputs. | tb13: no rail rises. ESD pulses are not simulated. |
| R23 | No defined level on MC_* lines | R814 and R821 to R823 pull down behind U1103, R1118 holds MC_OE low on the MCU side. The other pull-downs on the MCU side are gone (approved removal): firmware drives those pins. U1103 switches off with the analog rails. | Schematic, tb12 |
| R24 | Diode models at the data port | Hot diodes at data-sheet limits. R1125 (10 kΩ) keeps an open port near ground. | tb12: 50 µA into a host that is off, 0.5 V at an open port |

## The reviewer's open suspicions

| Suspicion | Answer |
|---|---|
| AON7544 land pattern | Confirmed. The library pattern leaves 0.14 mm between gate and source. New footprint from AOS drawing PO-00047, used for all 30 FETs. |
| Unused ANT pin, DECRF network | Kept as in Nordic's reference: ANT open, DECRF fed from DECA. No explicit Nordic text for an unused ANT on this package was found. |
| Transients: every channel state, 4.2 and 5 V, loss of supplies | tb08, tb12, tb15 and tb16 now cover the states, all four outputs driven, stopped clock, both orders of enabling, and loss of supply. Latch-up cannot be simulated. |
| Supply connected backwards to VIN | Unchanged and stated in DESIGN: the clamp shorts it, the external supply must limit the current. |
| Metastability, ESD, FET temperature spread, layout effects | Not simulated. Listed in REPORT under "What is not simulated". |

## Found while testing the changes

| Problem | Fix |
|---|---|
| Ranges and reverse trip chattered with nothing connected | C229, 22 nF per channel |
| Reverse trip released too slowly with the comparators swapped | Inputs reassigned within U208 |
| DAC pins 1.3 V above their supply after unplugging | C814 reduced to 100 pF |
| +3V3A outlasting the MCU rail by 0.32 V | D1207 |
| Hot diode leakage could charge an open data port | R1125 |
| SRC_EN alone, without OUT_EN, overshoots to 0.92 V at a 0.8 V setpoint | Firmware rule 5 |
| The limiter pulses into a dead short in ammeter mode, up to 5.87 A | Documented; the latch ends it after 7.11 ms |
| REV_N at 3.66 V through the pull-ups inside the gate drivers | R267 reduced to 1 kΩ |
| Only 4.6 V of gate drive at the output pair at 5 V output, after the new sensing resistors were added | R270 raised to 470 kΩ |
| With the range locked (N14), 0.8 V, 470 µF and hardly any load, the regulator had 18° of phase margin | Bleeder R222 150 Ω instead of 330 Ω, R246 820 Ω, R247 39 kΩ, C226 3.3 nF: at least 36.6 deg with a bank in circuit (tb04), and faster recovery |
| A shorter ammeter switch-on sequence would pull 59 A from the external supply | Not adopted; the sequence in DESIGN keeps the preparation step |
