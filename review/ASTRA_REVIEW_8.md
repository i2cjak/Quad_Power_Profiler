# Eighth independent order review

**NO. Hold the assembled prototype run and the combined order.** Commit `dc1e1ee6c2f382485cb1d0f981302652a01b7f68` against `65290909`.

**0 BLOCKING · 2 HIGH · 4 MEDIUM · 2 LOW · 8 findings**

The existing order conditions cover the known sourcing and assembly exceptions. They do **not** resolve two risks to the attached load. A supply step or short outage can exceed 6 V despite compliant wiring. A 0.8 V start can pass qualification on old charge and deliver 3.19 V. These are model-based risks to the load. I found no demonstrated damage to the instrument itself, missing hard hardware function or unmanufacturable feature that warrants BLOCKING.

- **Before board release**, resolve X1 and X2. Establish a supported input and start envelope with the revised rules and tests, or obtain explicit agreement to a restricted prototype for protected loads. X1 may change the board. X2 needs a demonstrated qualification rule. Do not release on the present unconditional claims.
- **The shell and base can be cut separately** if the electrical fix retains the connector and height envelope. X5 can be addressed in the compliant pad stack. Settle that before tightening the assembly. If new parts change the envelope, repeat fit before cutting.
- **Before enabling the affected functions or accepting a board**, correct X3 and X4 for the host and X6 for test coverage. X7 and X8 can wait for the next report build. Do the measurements at the end of this review on the first articles.
- **Keep both existing order gates** in `mfg/ORDER.md:14–24`. Secure one customer-supplied NRF54LM20A-QGAA-R7 for each assembled board, with no substitution. Require fill and cap on the nine U1101 vias or written acceptance for this open-via paste pattern and first-board X-ray. Confirm this separately with the fab since the standard order options do not encode it. Also keep the specified capacitor polarity preview. I have no confirmation of the parts allocation or the process agreement.

## Findings

### X1 · HIGH · The specified lead resistance still allows more than 6 V at the load

`DESIGN.md:221–229,273–279`, `mfg/ORDER.md:59`, `sim/tb/tb21_reverse_detector.py:39–44,125–131` (`tol`, `LO`, `TF`). J1001, R284/C247, Q203/Q204, VREG, shunts and Q213/Q214 to J1002. Same topology on all four. The 88 cases pair particular capacitances with particular currents and skip the high series resistance at the two shortest leads. The maximum among those samples is reproducible. It does not bound nearby combinations.

I changed the copied `sch_tb21_tol_176_200_500_15_{s0p8_10_10000,b300_1_300000}.cir` decks. The source changes at 2 ms with 1 µs edges. The outage goes 5 → 0 → 5 V with the return edge starting 300 µs after the falling edge starts. The step stays entirely within 0.8–5 V. Loop R includes source and contacts, 50 Ω still shunts L, load ESR is 10 mΩ. Series R includes R284 and capacitor ESR. Gear, relative tolerance 0.002, maximum step 100 ns, stop 4.01 ms. I integrated time above 6 V and replayed the four full rows through `Ammeter.tick` from RUN with VMON saved. All stayed in RUN with zero retries.

| Event | µH / mΩ loop | C247 µF / series Ω | Load µF / mA | Peak VOUT | µs above 6 V |
|---|---|---|---|---|---|
| Return, saved worst case of TF | 0.5 / 15 | 176 / 0.200 | 1 / 300 | 5.847 V | 0 |
| Return | 0.5 / 15 | 220 / 0.228 | 3.3 / 300 | **6.029 V** | 2.81 |
| Return | 0.5 / 15 | 176 / 0.228 | 3.3 / 300 | **6.079 V** | 6.48 |
| Return | 0.5 / 15 | 176 / 0.250 | 3.3 / 300 | **6.197 V** | 14.83 |
| Step | 0.5 / 15 | 176 / 0.250 | 4.7 / 10 | **6.021 V** | 37.66 |
| Step | 0.2 / 12 | 220 / 0.228 | 1 / 10 | **6.231 V** | 197.96 |
| Step | 0.2 / 15 | 220 / 0.228 | 1 / 10 | **6.107 V** | 1.52 |

The 0.2 µH lead is shorter than the sweep, allowed by the formula. Even restricting L to 0.5–5 µH leaves failures. The 0.250 Ω value is the project's tolerance trial. 0.228 Ω uses 28 mΩ from the [MA series table](https://pcbparts.dev/mcp/datasheet/C46550464) as a lumped ESR. Actual impedance versus frequency and layout need measurement. The 0.2 µH / 12 mΩ case drew 37.86 A, with 6.239 V at VIN and 6.231 V at VOUT only 6.68 µs after the step. The high reading reaches the load through the conducting path before a firmware decision. Reverse isolation can then retain charge. The 6.197 V return raised only 11 event samples that millisecond. A load rated to 6 V is exposed even if the operator follows the lead rule.

I repeated the 6.079, 6.021 and 6.231 V cases at 50 ns maximum step. I got 6.07877, 6.02056 and 6.23109 V. U214 inputs reached 5.328, 5.325 and 5.340 V respectively in these replays, outside the stated common-mode range. The response of a particular comparator there is uncertain. There is no absolute-limit breach in these three traces.

**Before ordering**, qualify a narrower supply and cable envelope including minimum L and source impedance versus frequency, or change the damping or clamping if this envelope must stand. Cross the short leads with both ESR ends, intermediate load capacitances, step times and returns. Retain the rated dummy load for bench qualification. A later firmware shutdown cannot protect against the first peak.

### X2 · HIGH · One low sample can release the start clamp into the old supply voltage

`DESIGN.md:221–229,264–266,275`, `sim/fw_rules.py:103–139`, `sim/tb/tb20_firmware_rules.py:100–143,320–330`. For U = 0.8 V, top = 0.968 V, high = 0.8588 V. The **rejection** requires three consecutive high readings. **Acceptance** takes one reading from 0.65 through 0.8588 V and a clear flag at the end of the row. A load pulse temporarily pulls the filtered terminal voltage down. Earlier high readings and earlier events in the row do not prevent RUN. The rest of the ramp then removes the limit and there is no upper check in RUN. The static separation calculation uses 56.5 mΩ and 1 A. It misses this transient.

I used the DAC and enables from the successful 0.8 V start in `sch_tb20_cok08.cir`, including the 100 µs output delay. I restored normal 5 and 20 µs clocks in place of the eightfold slowdown. The 10 µF / 10 mΩ load uses the bench's 0.2 V compliance function. It draws 1 mA, rises to 1 A in 1 µs at 23.600 ms, falls to 1 mA in 1 µs at 24.020 ms. I applied −28 mV referred to the terminal to each VMON reading, within rule 16. The supply is tb20's 0.8 V non-sinking source, 50 mΩ, with 100 µF behind 20 mΩ. C247 starts charged to 5 V. I replayed the computed samples, flags and fault through the actual reference from arm. The state transitions agree with the applied controls.

- VIN just before the pulse was 3.234 V. At 23 ms the state entered QUALIFY with 0.88982 V indicated. The transition clears the high counter. At 24 ms VOUT was 0.89525 V and the corrected monitor read **0.85656 V**. Five frames had events but the last was clear. It entered RUN. At 25 ms the reading was already 1.043 V.
- VOUT reached **1.82629 V at 26.676 ms**, still 1.81345 V at the 29.01 ms endpoint. Maximum steps of 3 and 1 µs agreed. This is over twice the stated voltage. A separate wrong-supply run at 5 V with the same rising edge, 1 A until 24.400 ms and −29 mV read 0.85569 V at 24 ms and reached **4.993 V** by 32.01 ms.
- The copied `weak()` fixture initializes **both** nodes of `CVS vin cvs` at 5 V. That capacitor starts at 0 V across it, so charge sharing already reduces the residual. This case needs only C247 charged and a discharged external reservoir. It represents an early connection, against the two-second recommendation. The wrong-supply case is the separate safeguard explicitly promised in rule 7.

I also tested the case intended by the W1 turn-down fixture, a supply just turned down **without removing the leads**. I initialized the low side of CVS to zero so that both capacitors actually start at 5 V. With 100 µF and the same 1 A pulse, −28 mV and 2 µs maximum step, VIN was 4.732 V before the pulse and 3.387 V at 24 ms. The reading was **0.85661 V**, RUN followed, and the load got **3.188 V at 28.990 ms**, still 3.181 V at 30.01 ms. Moving the rising edge 50 µs earlier and later gave peaks of 3.047 and 3.329 V. With a 1.2 A pulse and −20 mV I got 2.950 V. These tests start with the channel off and the correct new source setting. The two-second recommendation for an unplugged lead does not set a discharge time for an attached supply's output capacitor.

**Before ordering**, keep the start limit through a sustained qualification interval, reset qualification on events or load transitions and reject a previous high indication until safely requalified. Derive the high threshold and guard time for the real worst path, settling, load peaks and joint measurement errors. Test the above pulse across phase, with and without charge on the supply capacitor, also on 8a. If valid loaded and unsafe starts cannot be separated, require a verified discharged input and a no-load start or explicit acceptance of that restriction. The bleeder alone helps only after sufficient time.

### X3 · MEDIUM · Rule 12 and the compensated current table use different path limits

`DESIGN.md:84–93,114–116,237–244`, `sim/fw_rules.py:5–9,71–92`, `sim/tb/tb20_firmware_rules.py:296–326`. Subtracting 46.5 mΩ from the specified 50–65 mΩ yields **3.5–18.5 mΩ**. The test exercises 5, 10 and 15 mΩ instead. It also stops after 150 s. This matters even with nominal branches and a steady current.

At 0.066 Ω with compensation the picker selects all twelve, bank 54.857294 mΩ. Take a 50 mΩ unit, 4.2 V, 20 mA and a combined error of −29 mV. Using the project's own steady voltage model gives 4 × VMON = 4.169833 V. The rule counts 4.099622 W in the bank, adding 0.099622 mJ each ms. With valid frames and no fault, I ran `Source.count` to **bank power at tick 301137**. Even at zero load this error gives 4.02010 W, enough for cutoff after 1493 s. `permitted()` returns **−0.03 A** at this setting. At the 3.0 and 3.7 V printed currents of 0.42 and 0.16 A, the same calculation gives 4.07592 and 4.10591 W, about 395 and 283 s to cutoff. These are rule calculations for a unit inside the written range. Whether a particular unit reaches that endpoint is to measure.

**Correction before enabling compensation.** Calibrate the effective compensated path or use the same subtraction and range throughout. Test the sign of every steady counter increment including at zero load. Recompute both rows and report unavailable settings where even idle accumulates heat. Clipping the displayed current to zero alone fails there. This can be fixed after board order.

### X4 · MEDIUM · The resistance accuracy claim still assumes a nominal unit

`DESIGN.md:84–86,237`, `sim/bench.py:96–112`, `sim/tb/tb09_esr.py:7–18`, `sim/REPORT.md:641–665`. With the new mandatory nominal picker, 0.114 Ω selects a 55.235615 mΩ bank. A 50 mΩ unit reports **105.236 mΩ**, 7.69 % low. At 0.157 Ω a 65 mΩ unit gives **168.518 mΩ**, 7.34 % high. Even within the separate 5–15 mΩ compensation assumption, 0.067 Ω with 5 mΩ gives **60.668 mΩ**, 9.45 % low. The claim is 3.2 %. Even nominally, 9.956 Ω gives 9.627109 Ω, 3.30 % low. tb09 uses 1,500 log-spaced points per interval, subtracts `fixed()` then calls the picker with zero path, and includes compensation up to 220 Ω. That test does not exercise the guaranteed operating combinations of rule 11.

The recorded resistance can be accurate while the requested droop is missed. **Correction before publishing the specification.** Keep the chosen nominal selection, give the achievable calibrated value and error before arming, and state the accuracy over the specified paths. Use the rule 11 picker directly for the grid and label off-policy simulations separately. No hardware change follows.

### X5 · MEDIUM · The new 3 W resistor stands higher under the continuous gap pad

`mech/ENCLOSURE.md:32,37–38,51,57`, `mech/hardware.csv:6`, board STEP at (30.50, 47.60) and (87.70, 47.60) in assembly coordinates, R601/R701. The [CRA2512 drawing, p. 2](https://pcbparts.dev/mcp/datasheet/C840616) gives **0.90 ± 0.10 mm**. In the STEP both tops are at Z 2.2012, just 0.6012 mm above the seating plane. The shell seat is at 3.35. Even ignoring solder standoff, the real gap is **0.75–0.95 mm**. The 1.5 mm sheet would need **37–50 % compression** locally, nominally 43 %, versus the stated 23 %. R602/R702 next to these parts are [0.55 ± 0.10 mm](https://pcbparts.dev/mcp/datasheet/C309535), nominally 20 % pad compression before solder.

The [specified pad's pressure curves](https://www.tglobal-usa.com/wp-content/uploads/TG-A3500F_Fiberglass_Reinforced_Thermal_Pad_US2602.pdf) show about 21–27 % deflection at 50 psi for the adjacent 3 and 1 mm thicknesses. There is no 1.5 mm trace or proven maximum there. The same sheet and [exact ordering code](https://www.digikey.com/en/products/detail/t-global-technology/TG-A3500F-100-100-1-5/11492464) give 3.0 W/(m·K), versus 3.5 in the case list. The local high spot can take disproportionate force, bow the board or unload neighboring contacts. It does not hit bare aluminium. No measured force or joint failure is implied.

**Correction before closing the case.** Use the real mounted heights in the stack calculation. Split or locally relieve the pad over the two taller parts and size the local material to the measured gap and its compression data. Check seating without forcing the screws, board deflection, contact marks on every bank part and temperature. Correct the conductivity. This permits the existing machining if the pad stack is adjusted.

### X6 · MEDIUM · The 2 ms outage test forces an early shutdown that rule 7 cannot make

`sim/tb/tb06_ammeter.py:11–13,27`, `sim/make_report.py:61`, `sim/REPORT.md:338,381–384`, `sim/fw_rules.py:99–102,124–125`. The 5 V source goes to zero at 2 ms and returns at 4 ms. The test drives AMM_EN and OUT_EN low at 3 ms. Its 497.6 µs number samples VOUT directly against 0.7 V. The actual loss rule requires three low ticks below 0.60 V using the filtered monitor.

I added VMON, extended to 6.01 ms, and replayed the 10 Ω, 10 µF deck both ways. Forced opening reproduces the reported **6.63 µV** peak after return. Leaving the enables high gave reconstructed readings of **0.2426, 0.0153 and 4.9388 V** at 3, 4 and 5 ms. The reference remains in RUN and the load sees **4.9403 V**. An operator relying on this example could expect a discharged device to stay off. The true behavior is consistent with the stated debounce time. tb20 separately tests returns after a real shutdown.

**Correction before using the test for acceptance.** Label this as forced isolation, use a return after the actual decision and strobe for the shutdown test, and keep the 2 ms return as an armed recovery. Score filtered VMON separately. This needs no board change.

### X7 · LOW · The reverse-charge calculation includes other VIN loads

`sim/tb/tb21_reverse_detector.py:10,175–178`, `sim/make_report.py:204`, `sim/REPORT.md:1734`, `DESIGN.md:279`. The estimator subtracts only R284 current from source current. R285 alone takes 2.27 mA at 5 V. C217 and the other VIN branches also remain. On the same 5 → 3.3 V, 1 V/ms, 470 µF case I placed a zero-volt probe in the copied deck at Q203's VIN drain and integrated negative current after 2 ms. At 450 mA the existing expression gives **24.044 µC** versus **24.938 µC** through Q203. At 470 mA the figures are **20.718 versus 23.477 µC**. The supply itself absorbed 380.88 µC gross in the 450 mA case. The 80 µC channel criterion still passes in these trials. A sink sized from the channel figure alone would be inadequate. Use the direct probe for channel return, keep input return separate and regenerate the summaries. This can wait for the next test build.

The upward “73 mV” is the maximum **from the VIN socket**, as defined at `sim/tb/tb21_reverse_detector.py:175`. From the source at the far end of the lead I got **128.79 mV** below 5 V at 6.2 ms on the 470 µF, 0.5 A upward ramp. VOUT was 4.87121 V then and settled to 4.93957 V, with 1.208 A peak source current. Maximum VIN-to-VOUT drop on this trace was 68.41 mV. State both reference points when budgeting headroom.

### X8 · LOW · The generated summary uses a different overload threshold from the test

`sim/make_report.py:181`, `sim/REPORT.md:1427,1715`, `sim/tb/tb20_firmware_rules.py:327–334`. The summary says the rule always acts at **35 % above the limit**. The 41 tests use **1.03** times the calculated point of positive accumulation with exact readings. That point differs from the published conservative service limit. For example, at 0.249 Ω, 5 V and 56.5 mΩ, `permitted()` gives 0.35 A. At 0.4725 A (35 % above it), with exact readings and the same 1 % branch allowance as the test, the hardest branch is counted at 92.52 % of its rating and the bank at 2.316 W. Neither counter grows. The host could apply an incorrect pass criterion to an acceptable unit. Give the tested **3 % above the exact-reading accumulation threshold** and the population in the generator. Also change its compensated range to **66 ≤ setting < 112 mΩ**. Regenerate with the other text corrections.

## Closure of the last reviews

“Closed” refers to the specific previous failure. Bench qualification remains necessary. Parenthetical IDs refer to the new findings.

| ID | Disposition | Basis |
|---|---|---|
| V1 | Closed | No event-dependent current ceiling remains. The 9 A replays below now accumulate and trip. R601/701 and R602/702 have the specified higher ratings. No sustained above-rating counterexample found. |
| V2 | **Not closed** | The added network reduces the earlier peaks substantially. It still exceeds 6 V in the stated envelope, including at nominal capacitance (X1). The timing of one return test also needs correction (X6). |
| V3 | Closed | The uncompensated rows at the printed means pass the independent milliohm check, including the former 0.249 and 0.430 Ω holes. The additional compensated promise fails separately (W3). |
| V4 | **Not closed** | The sweep now includes the heavy falling loads, but the return measure undercounts Q203 and the text does not identify the source of the lag figure (X7). |
| V5 | Closed | The revised scoring moves clock and data thresholds independently, includes both end transfers and publishes conditional negative margins. |
| V6 | Closed | Rule 13 and the order procedure establish 3.3 V first, specify complementary inputs and distinguish the channels. The on-state comparator replay passed. |
| V7 | Closed | The particular wrong supply grouping, old peak constant and description of the 0.88 A load are corrected. A separate mismatch remains in the new text (X8). |
| W1 | **Not closed** | Discharge works in isolation. A start on a turned-down supply can still apply several times the declared voltage (X2). |
| W2 | **Not closed** | The loop inequality alone is insufficient. 0.5 µH with 15 mΩ fails on a step and on return (X1). |
| W3 | **Not closed** | Picking nominal branches fixes the uncompensated current issue. The compensated path under rule 12 goes below the range tested (X3). The terminal setting claim also needs qualification (X4). |

## Requirements since review 7

| Requirement | Present status and change |
|---|---|
| Two 12-step banks with bypass and overload shutdown | The demonstrated indefinite heating defect is **closed in the reference**. All branches remain. The unconditional current and setting claims remain **unmet** for some units. Thermal contact now needs a different local stack. |
| 0.8–5 V inline operation and reverse protection | **Release risk remains.** A 6 V ceiling on returns and the new start ceiling both fail in the supplied circuit model. Reverse protection itself still needs bench measurement. |
| Four simultaneous 100 ksps channels | Still to measure. Wider timing results and the unit screen are corrected. |
| Connector access and machinable 6061-T6 case | Machined geometry still passes the file checks. The new resistor package changes the compliant interface, with no rigid collision found. |
| Electronics under $80 per unit | Still met at saved prices. $73.9602 became **$76.1786**, leaving **$3.8214** including the budgeted MCU, before board, assembly and case. |

I found no other changed hard requirement. The settled architecture, 15 V contract, twelve steps, MCU choice and absence of the final control program are outside the findings.

## Checks I made

I checked HEAD and the working tree, read the delta, project intent and review history, and used a Git archive of the named commit under `/tmp`. Paths below are relative to the repository. All modified fixtures and generated test results stayed in scratch. I used the standalone CLI on the copy and the project's existing ngspice decks and models. No live editor, save, zone refill, manufacturing export, supplier upload or order. The only repository write was this report.

### Heat, picker and voltage limits

I replayed the three `sim/netlists/sch_tb20_spike_*.cir` cases with added probes at the ends of the hardest-working resistor. At 5 V the 9 A demand rises and falls in 4 ns, with 84.889 ns flat and 1 µs period. The range is locked. I integrated resistor voltage squared divided by its resistance from 1 to 2 ms, used the 20 VMON readings and the good-frame mask, and repeated the last complete row through `fw_rules.decide`. All three second rows had 100 good frames. Times are extrapolated decisions from simulation start, before command delay.

| Target | Measured branch in model | Actual W | Counted W | Threshold W | Branch trip |
|---|---|---|---|---|---|
| 0.430 Ω | R603 | 2.1960 | 3.2986 | 1.90 | 0.568 s |
| 0.249 Ω | R602 | 1.0533 | 2.8972 | 1.90 | 0.793 s |
| 0.300 Ω | R603 | 0.9361 | 2.0813 | 1.90 | 4.383 s |

Only the first exceeds its present rating. Even extending the first periodic load by 1 ms command delay, 100 ms watchdog time and 0.361 ms release gives about **0.131 J above the 2 W rating** through cutoff, versus 0.8 J in the rule. This is a calculated comparison. For the release delay I used the saved tb20 reset result of 360.7 µs on shorted branches, rounded up. The corresponding normal command result is 69.6 µs. I did not measure either delay. The last two illustrate the cost of the conservative bound. The reference no longer uses an unflagged peak assumption. This is evidence for the tested loads, without a guarantee for arbitrary driven or reactive terminals, thermal derating or a stalled controller.

I separately parsed the 19 ordinary rows and two compensated rows in `DESIGN.md`. I used `pick` and `bank` and independently checked steady branch and aggregate counter slopes, terminal short and collapse at 1 mΩ spacing, including both figures at shared row edges. I verified that the four voltage columns pick identical sets where applicable. At fixed setpoint the lowest monitor reading is worst for each inequality, so I used −30 mV and a 1 % higher bank drop. This checks indefinite operation algebraically, without the 150 s limit. All **118,812** ordinary target/voltage/path combinations passed at 50, 56.5 and 65 mΩ. The **414** unique compensated combinations at 5, 10 and 15 mΩ also passed. With literal rule 12 subtraction I found **19** positive aggregate slopes at 3.5 mΩ even taking the lower current on shared edges. None at 18.5 mΩ. X3 uses smaller error and nominal branch values to reproduce a trip.

### VIN and the rest of the channel

- **Damping versus lead drop.** Raising loop resistance in the 6.197 V return to 20, 35 and 50 mΩ gave 6.034, 5.567 and 5.162 V. The 6.021 V step gave 5.493 V at 35 mΩ. These are candidate points for qualification only. More resistance also consumes low-voltage headroom. In a 0.8 V source start at 1 A, 5 µH and 60 mΩ, the socket saw 0.7400 V and VOUT 0.6751 V. With −29 mV monitor error the result was “no supply” at 43 ms. A 1 µH / 100 mΩ pair did that even with zero error. VIN at the socket was already below 0.8 V in both examples. Specify where U is measured and allow for the drop at the load current when selecting leads.
- **Current, leakage and accuracy.** R285 takes 2.273 mA and 11.36 mW at 5 V. With 50 mΩ feed and 200 nA demand I reran the tb06 DC decks with and without the added paths. Source current rose from 0.05724 to 0.42087 mA at 0.8 V and from 0.40978 to 2.68243 mA at 5 V. Using the nominal first-range gain, indicated current changed by less than 0.001 nA in this idealized comparison. The extra load is upstream of the shunts. The [220 µF polymer data](https://pcbparts.dev/mcp/datasheet/C46550464) give ±20 %, 2.9 A ripple at 100 kHz, and a 1.1 mA leakage ceiling after two minutes at rated voltage. Actual leakage at 5 V, coupling through shared copper and the 200 nA reading beside an input transient are to measure.
- **Inrush and discharge.** For 5 V through 50 mΩ plus 0.2 Ω, the first-order limit is 20 A, time constant 55 µs and resistor energy 2.20 mJ at 220 µF. In the forced-open X6 replay I got 19.81 A peak through R284 and 2.19 mJ. The tb06 18.4 A value starts counting 5 µs into the return. The [PT2512 overload test](https://pcbparts.dev/mcp/datasheet/C309535) does not specify repetitive operation at this pulse shape. Measure single and repeated plug-in stress. Connect before enabling a current-limited supply and check for foldback, output-capacitor discharge and reverse absorption. With 264 µF and 2222 Ω the isolated time constant is 0.587 s, giving 0.909 V after 1 s and 0.165 V after 2 s from 5 V. The bleeder cannot enforce this timing on external capacitance.
- **Reverse current and restart.** X7 measures return directly. I also replayed `sch_tb20_crev1.cir` with the actual declared 3.3 V and regenerated DAC steps, since tb20's `running` setup leaves the default 5 V declaration. With 3 A of feedback for 3 µs and a 1 mA load, the reference paused at 5 ms, entered QUALIFY at 28 ms and RUN at 29 ms, one retry. Final voltage was 3.29979 V and current 1.000 mA. Supply peak after the pause was 3.26 A versus 3.40 A with the default declaration. The polarized capacitor remains directly exposed to wrong polarity through R284. The existing current-limit warning is necessary. There is no evidence here of damage from normal reverse current at VOUT.
- **Timing and logic.** I re-extracted `clock_lines.json` from the board and compared bytes, then reran tb22 and reproduced all 59 rows byte for byte. Minimum hold/setup in ns were +0.66/+2.12 for 1.35–1.95 V, −0.46/−1.75 for 1.15–2.15 V and −3.57/−3.93 for 0.99–2.31 V. The wider results are sensitivity tests. At the middle band, R835 and R836 still have negative hold and R838 negative half-cycle setup. I ran the twelve tb13 pattern decks at 1.65 and 0 V thresholds, read the four bits at 19 and 30 µs and checked inversion. All twelve on-state words matched. Minimum sampled comparator margin was 1.648 V on and 2.47 mV off. These are comparator tests. Only the assembled serial chain can prove bit order and phase.
- **Report generation.** I counted 2,258 PASS entries in 31 saved tables, 1,485 on channel 1 or shared and 773 on channel 4. Regenerating `sim/REPORT.md` from them reproduced every byte. The revised tb12 summary separates warm/cold and the two port falls. The 102.1 and 102.7 mV rows now round to 102 and 103 mV respectively. The old peak-current text is gone and the 63 % load is correctly described. Regeneration also reproduces X6–X8.

### PCB and release package

The board paths are under `boards/quad_power_profiler/`, the released layers and assembly files under `mfg/quad_power_profiler/`. Coordinates here are KiCad mm, front view, positive Y toward the sockets.

- KiCad 10.99.0-bp.17.4 ERC and DRC with schematic parity and all track errors gave zero reported errors, warnings, unconnected items or parity differences under the configured checks. I kept the ignored checks unchanged. All 22 entries in `SHA256SUMS` matched. The saved fab profile for 4 layers, 1.6 mm, 1 oz and ENIG reported no conflicting or extra-cost rules. Its 0.09 mm track/space, 0.20 mm minimum via drill, 0.45 mm via diameter and 0.05 mm ring limits are met. The board uses 0.15 mm minimum track and project clearance. The profile suggests 1 mm silk text instead of a 0.8 mm project floor. The new capacitor reference is 1 mm with 0.15 mm stroke.
- Compared to the old board there are twelve added placements and only four changes to existing placement/value/part records, all bank MPN updates. No old placement was removed. The ADC sheet delta is field presentation. I checked pin sets in `plan/netlist_reviewed.txt` against transformed board pads, excluding PCB test points from the pin lists. **3,344 pins on 716 reviewed nets** matched. The PCB also has 67 further nets. I checked the new component pin maps, model values and polarity in `channel.kicad_sch:45610,68757,77245` and the two bank changes in `esr.kicad_sch:11383–11406,14137–14160`.
- I decoded Gerber aperture flashes including macros, strokes and filled polygons, joined intersecting copper on each layer and linked plated drill centers across all four layers. I assigned nets using transformed PCB pad centers independently of Gerber net attributes. **3,631 named pad entries on copper, 783 nets mapped one-to-one to 783 pad-bearing groups**, no opens or shorts. Each via landed on its assigned group. The algorithm approximates circular features with polygons and uses hole centers for barrels. The Edge.Cuts endpoints make one closed circuit spanning 238 × 135 mm.
- The plated file has 2,863 holes and slots and the unplated file 8. Board and file agree by center at drill precision, diameter, slot length and plating class. All 2,780 vias use 0.30 mm drills, 971 on 0.50 mm lands and 1,809 on 0.60 mm lands. I tested drill disks against **3,579 front paste, 3,639 front mask and 94 back mask apertures**. Zero via holes under paste, nine in front mask and zero in back mask. The nine are precisely the U1101 grid in the order notes. Its 16 windows have 61.86 % coverage of the 4.7 mm square and 0.104 mm nominal minimum drill-to-paste distance. The minimum for the full board is 0.071 mm. This does not exclude solder moving into the exposed holes during reflow.
- I expanded both BOMs and checked against saved schematic instance references, board properties and placements. All 1,084 fitted references appear once across 145 lines, with matching values, package names, MPNs, makers, codes and quantities. All placements match board X, inverted Y, rotation modulo 360° and top side. The remaining 54 footprints are 44 test points, seven holes and three fiducials. The four groups of three sockets retain 13.5 mm pitch, one 2 × 6 header each and both USB-C ports remain.
- From `mfg/bom/prices.json` I got $76.1786 / $74.8260 / $69.2353 / $63.2654 / $50.9145 per unit for 1 / 2 / 5 / 10 / 100 units. The fab's minimum run in the notes is five bare boards with at least two assembled. I looked up the 144 catalog codes in the parts snapshot. All had enough for five sets, 85 categorized as extended. The qualifier on SN74HC194DR(LX) agrees with the LX manufacturer field. C46550464, C309535 and C840616 are extended. The MCU entry is customer supplied, saved stock 0 and budget price $5.94. These are snapshot checks only.

#### Changed copper and orientation

The four VIN cells repeat at X increments of 57.20 mm. The rear pad of the first VIN socket at (41.50, 146.98) leads to R284.1 at (37.4375, 140.20) and R285.1 at (36.525, 136.85). R284.2 and C247.1 share a dedicated front copper area of 27.68 mm² in this cell. R285.2 and C247.2 are grounded. R285 has a 0.50 mm VIN connection. Each cell adds eight VIN vias in two columns and six ground vias flanking C247.2. I matched the drill and copper geometry for all 56. The minimum front clearance from these via flashes to other nets was 0.355 mm or more.

| References | Centers on first copy and rotation | Minimum from front pad flashes to other nets |
|---|---|---|
| R284/384/484/584 | (40.40, 140.20), 0° | 0.430 mm |
| C247/347/447/547 | (47.90, 138.00), 90° | 0.455 mm |
| R285/385/485/585 | (37.35, 136.85), 0° | 0.200 mm |
| R601/701 | (60.50, 117.40), 90° | 0.225 mm |
| R602/702 | (68.20, 117.40), 90° | 0.200 mm |

C247 pad 1 is at Y 140.70 toward the sockets, pad 2 at Y 135.30. The front silk plus is centered near (46.053, 142.044), with the same offset on all four. The two paste apertures are 3.50 × 1.60 mm with 1.90 mm between them. This is consistent with the lead positions of MA25V220M6X8. The negative stripe goes away from the sockets. On the banks, R601.2 and R602.2 join VSNS1, their other pads join Q602 and Q603 drains respectively, with the analogous VSNS2/Q702/Q703 connections. The [3 W and 0.1 Ω code](https://pcbparts.dev/mcp/datasheet/C840616) and the [2 W and 0.2 Ω code](https://pcbparts.dev/mcp/datasheet/C309535) match the BOM. The latter includes all four damping resistors. The 2512 lands overlap the terminations. R601 uses 3.35 × 1.225 mm lands with a 4.70 mm gap, smaller than the recommended 4.0 × 2.1 mm with a 4.1 mm gap. Check wetting and heat spreading on the first article. I found no geometric open.

### Case and assembly

I checked the embedded board and shell STEP hashes in `mech/enclosure_assembly.sc` against the separate STEPs. FreeCAD read the two shop parts as one valid solid each, both 248 × 142.5 mm, heights 25.2 and 3.5 mm and volumes 174.3162 and 119.1873 cm³. The two CNC specifications and four legend DXFs are present. I reran `mech/checks/fit.py` in five shards on the copy. For 1,158 board bodies and 35 hardware bodies there was no unintended overlap. The 34 intentional gap-pad contacts have at most 0.0234 mm³ modeled overlap. Closest component to shell was 0.300 mm. The six plug gauges passed, with worst tested clearances of 0.114 mm at USB and 0.137 mm at the headers. I also reproduced the insertion search at 0.1 mm.

Using X = board X − 30 and Y = 165 − board Y, the four new capacitor cans center at X = 17.90, 75.10, 132.30 and 189.50, Y = 27.00. Direct solid distances on all four gave top Z = 9.2712 mm, **5.929 mm to shell** and **0.623 mm to the neighboring light pipe**. The body diameter tolerance of ±0.5 mm consumes up to 0.25 mm radially. Verify lateral placement and pipe fit. The four bank resistors in X5 all use the same 0.6012 mm high STEP body, which explains why the nominal fit report misses the local compression difference.

## Evidence limits and first articles

I read the prior approvals and review history, the saved result tables, project operating limits, and order and shop instructions. I did not repeat the entire suite, re-export the designs, verify live parts allocation or establish an actual fab commitment. The circuit evidence uses the project's models and copied fixtures. The KiCad runtime has no schematic sim-run command. I did not infer performance from a green result count. The three X1 attempts at relative tolerance 0.001 and 50 ns maximum step stopped on solver time-step errors and are excluded. Only complete runs are used above.

**To measure after the release decisions.** Use current-limited power and a protected, pulse-rated test fixture first. Capture VIN, VOUT, both U214 pins, EVT, current and return charge for X1, X2, normal restarts and reverse events. Include source foldback, lower-voltage turn-down, open leads, simultaneous channels and the neighboring 200 nA range. Check real branch energy through cutoff and watchdog reset, R284 pulse temperature, closed-case bank temperature, contact marks and seating. Keep the existing first-board solder, polarity, connector, power sequencing, calibration, 104-bit cold/warm pattern and sustained four-channel throughput checks. No hardware measurements were available for this review.

