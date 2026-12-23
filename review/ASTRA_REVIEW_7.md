# Seventh independent release review · Quad Power Profiler

**NO. Hold the assembled board and the combined order. The shell and base can be released separately.**

**1 BLOCKING · 1 HIGH · 4 MEDIUM · 1 LOW · 7 findings**

At `65290909ee08135c6c6b1778e819160efdac6e2d`, the firmware reference can leave a 2 W resistor dissipating 2.196 W indefinitely in a periodic overload model. An unexpected return of 5 V can put 8.37 V on the load while the firmware stays in RUN. The copper, assembly data and revised case passed my file checks. No hardware measurements were available.

## Decision for one prototype run

- **Before ordering the assembled board**, close V1 and recalculate the service limits in V3. Resolve V2 with the user. The proposed input restriction and residual exposure require an explicit decision because the alternative may change the board. Include the corrected slow-ramp behavior in V4 in that decision. I would keep the approved firmware architecture and all twelve steps. I found no independent fabrication obstacle in the changes.
- **Existing order conditions are adequate if fulfilled.** For the run in `mfg/ORDER.md:14–22` (five bare boards, at least two assembled), secure one customer-supplied NRF54LM20A-QGAA-R7 per assembled board, with no substitution. Get the fab's agreement to fill and cap the nine U1101 vias or written acceptance of the open barrels with this paste pattern and first-board X-ray. Keep the special instruction with the order. The standard options alone do not convey it. I did not verify allocation or obtain that agreement.
- **Before first-article acceptance**, correct the timing screen and test procedure in V5–V6, then measure. V7 can wait for the next documentation build. No board change is justified by those timing sensitivity results alone. The case needs the specified finished gauges and ordinary physical fit checks. If an electrical remedy changes connector locations or height, recheck fit before cutting.

## Findings

Paths beginning with `plan/` are relative to `boards/quad_power_profiler/`. Manufacturing paths below use `mfg/quad_power_profiler/`. Board coordinates are in mm as seen from above. I use “load” for the device under test. Electrical numbers below are simulations or calculations.

### V1 · BLOCKING · A shorter pulse defeats the new 6.5 A ceiling

**Location.** `DESIGN.md:87,201,208–214`, `sim/fw_rules.py:32–39,65–81`, `sim/tb/tb20_firmware_rules.py:44–62,155–164`. U208C, R223/R224/R227–R229, VSNS1 → R603 → Q604 → VISO1, also R602/Q603 and the channel 2 copies. The [PT2512 power code](https://pcbparts.dev/mcp/datasheet/C875887) and [2512 1W code](https://pcbparts.dev/mcp/datasheet/C83749) agree with the 2 W and 1 W limits used here.

**Mechanism.** U208C sees a filtered waveform. The threshold sweep fixes mean demand at 1.2 A, mostly on G1, and varies amplitude and frequency. At 1 MHz its 8 A demand lasts 150 ns including the equivalent area of the slopes. A shorter pulse gives the detector less time. The quantity needed by rule 12 is an upper bound on mean square divided by mean. An unflagged waveform reached **8.759 A** at 1 MHz. The test at 3 MHz with 100 or 300 nH does not cover this case. Rule 12 invokes that lead assumption above 1 MHz.

**Reproduction.** In scratch I used the circuit of `sim/netlists/sch_tb20_edge_1_6p0_1000.cir`, including the detector corner, 5 V source, LOCK high, compensation and bypass off, 100 pF with 10 mΩ ESR, clocks running. I selected `pick(0.43,5)` (G3/7/8/10/11/12, 0.421636 Ω including the path), added R801/C802/XU803 from the tb17 acquisition fixture and used the following load.

```spice
VCNV cnv 0 pulse(0 3.3 0 5n 5n 9.2u 10u)
VCX cx 0 pulse(0 1 100u 4n 4n 84.888889n 1u)
BPX out 0 I=V(cx)*9*0.5*(1+tanh((V(out)-0.2)*30))+V(out)*1e-6
```

Gear, relative tolerance 0.002, maximum step 20 ns, 3.21 ms total, no external lead in this test as in the threshold sweep. I integrated the squared voltage across the **resistor itself**, divided by its resistance, over 2–3 ms. I fed the sampled ADC input, tags, EVT, FLT_N and the 20 VMON readings per millisecond to the reference with the first sample at 9.995 µs and zero monitor error. The following are steady values.

| Requested Ω | Strongest branch | Mean / peak bank A | Actual W | Counted W | Counter threshold W | Outcome |
|---|---|---:|---:|---:|---:|---|
| 0.430 | R603, 0.39 Ω | 0.80005 / 8.98335 | **2.19596** | 1.79601 | 1.900 | On |
| 0.249 | R602, 0.20 Ω, G2/5/9/11/12 | 0.80004 / 8.98993 | **1.05331** | 0.91287 | 0.950 | On |

On the first load, mean 4 × VMON was 4.65940 V, VOUT stayed above 1.155 V and FLT_N above 3.298 V. After the initial five flagged frames the next two milliseconds each had 100 valid frames and no flags. Ten sampling phases 100 ns apart gave 1.79601–1.79603 W. Repeating the last measured row through `Source.tick` to 20,001 ticks gave maximum R603/R602 counters of 0.00712/0.01053 J and both returned to zero. True dissipation would consume the respective 0.8/0.4 J allowances above 95% in **2.70/3.87 s**. This is a periodic extrapolation. The task is healthy and keeps feeding the watchdog.

**Cross-checks.** The bench uses R229 = 19.710 kΩ to include offset. With R229 = 19.800 kΩ, R224 = 10.10 kΩ, R223 = 9.90 kΩ, R227 = 198 kΩ and R228 = 22.22 kΩ, all five resistors are within 1% and there is no added offset. In a separate 2.11 ms run R603 still dissipated 2.196 W, with 100 valid, unflagged frames in the second row and 1.797 W counted. At the original corner, 10 ns slopes with the same area gave 2.157 W. Without the ADC fragment at relative tolerance 0.001 I got 2.196 W. The nominal divider did raise EVT on the 9 A test. This is a corner failure. These peaks are accidental overloads, well outside the 1.2 A service peak.

**With lead inductance.** I also replaced the current sink by a 60 mΩ switched load with conductance proportional to a 0–1 pulse (3 ns slopes, 87 ns flat, 1 µs period, same 100 µs start). I added a 10 nH lead shunted by 100 Ω, then 100 pF and an illustrative load-side clamp to ground (anode at ground, IS = 1 pA, N = 1.2, BV = 12 V, IBV = 1 mA, RS = 0.2 Ω, CJO = 100 pF). With the all-1% divider above, the last millisecond of a 2.2 ms run gave 0.803 A mean, 10.19 A peak, **2.225 W** in R603. The second complete firmware row had 100 valid frames, zero flags, 1.799 W counted and no trip when repeated. The clamp belongs to the simulated load fixture. The instrument terminal peaked at 5.08 V and the far side of this artificial fixture at 14.23 V. This test requires a pulse-rated fixture. With 8 nH, 70 mΩ and 4 ns slopes at the original detector corner I got 2.342 W actual and 1.852 W counted. Inductance matters greatly. A separate 1.1 MHz, 12 A demand at 0.86 A requested mean with 100 nH and the compliant current sink gave just 2.85 A peak and 0.082 W in the last 100 µs. I would not extrapolate the failure to every cable.

**Effect and smallest correction.** This misses the required firmware shutdown. Destruction time and the lead impedance of a real fixture remain to measure. Until a tighter bound is demonstrated, use the full available voltage bound in every bank tick, with tolerances, including ticks without EVT. Apply the same peak assumption to the picker and permitted-current calculation. On the 0.43 Ω replay, using the event-path bound gives 3.277 W and positive accumulation. Retest through actual cutoff and watchdog delay. Sweep pulse width independently of frequency and peak, including short connections and the picker-selected combinations. Recompute V3 with the corrected rule.

### V2 · HIGH · An unexpected supply return can overvoltage the load before rule 7 acts

**Location.** `DESIGN.md:69,198–201,239–240`, `sim/fw_rules.py:93–122`, `sim/tb/tb21_reverse_detector.py:22–36,75–80,114–117,139–156`, `sim/REPORT.md:1823–1866`. J1001 → Q203/Q204 → VREG (C214/C218) → shunts and bypass → Q213/Q214 → J1002, with U214A/D214 and U208D.

**Evidence.** I replayed the 50 mΩ, 1.5 µH input lead with 50 Ω across the inductance, 10 mΩ load ESR and 1 µs supply edges. Time above 6 V is integrated at VOUT. In the first three rows I added VMON to the saved signals and ran `Ammeter.tick` from RUN on the resulting 1 ms rows.

| Input event | Load | VOUT peak | Above 6 V | Firmware |
|---|---|---:|---:|---|
| 5 V disappears for 300 µs and returns | 1 µF, 0.3 A | **8.368 V** | 137.6 µs | Stays in RUN |
| 0.8 → 5 V, ordinary detector | 10 µF, 10 mA | 7.236 V | 3.025 ms | Stays in RUN |
| Same, detector silent out of range, high forward-voltage clamp | 10 µF, 10 mA | 7.627 V | 3.429 ms | Stays in RUN |
| 0.8 → 5 V, ordinary detector, turn off after detection | 10 µF, 200 nA | 7.241 V | **at least 11.986 ms** | Opens, stored charge remains |

For the return in `sch_tb21_back_300_1_300.cir`, loss starts at 2 ms. At 3 ms the last reconstructed terminal reading was 4.973 V. Only 11 of the 100 flags were high. Neither the 3 ms low-voltage decision nor the continuous 1 ms EVT decision operated. Reducing the maximum step from 100 to 50 ns gave 8.36806 V. For 200 nA the state machine requested a pause at 4 ms. I applied AMM_EN and OUT_EN low and DAC near zero at 4.1 ms, using tb20's 100 µs control delay. At 14 ms, 12 ms after the step and before the next preparation, **7.227 V** remained. This also reproduced at 100 ns maximum step.

The [AiP3206 input limits](https://pcbparts.dev/mcp/datasheet/C52994643) are VCC + 0.2 V common mode and VCC + 0.5 V absolute. With +5VA at 5 V the silent case reached 5.385 V and spent 5.403 ms with both inputs above 5.2 V. I found no absolute-limit breach there. The delayed-detector set WC still ends 400 µs after the step. When the detector changed from silent to a false reverse indication at +14 µs, VIN peaked at 18.33 V. VOUT was still 5.823 V at that endpoint. Extending the run with the pause at 4.1 ms gave 1.230 ms above 5.5 V. The new 8–9 V test ceilings describe what the model accepts. They establish no safe limit for a particular 5 V load.

**Effect and smallest correction.** Disarming before deliberate changes is sensible. An external supply dropout or intermittent contact can occur with the operator following those instructions. Lead energy charges the load, and reverse isolation hinders discharge. A connected load can exceed its absolute maximum. The user accepted firmware handling, but the slew restriction and residual exposure still lack approval. Before release, obtain explicit acceptance of a restricted prototype envelope with a qualified supply, controlled leads and transient-rated or independently protected loads. State that unexpected fast returns remain hazardous. If ordinary 5 V loads must survive those returns, qualify damping or a clamp against the agreed voltage-versus-time limit before freezing the board. Keep the firmware interlock. Use a rated dummy load for `mfg/ORDER.md:57`.


### V3 · MEDIUM · The 1 A line includes settings that shut off under steady load

**Location.** `DESIGN.md:84–102,208–214`, `sim/fw_rules.py:38–40,67–88`, `sim/tb/tb20_firmware_rules.py:169–173,261–277`, `sim/REPORT.md:1395`. The first row covers **0.1 to 0.5 Ω** at four voltages. tb20 samples 0.10, 0.15, 0.20, 0.30 and 0.50 Ω in this interval. It tests the result of the function that generated the table.

**Evidence.** I checked the picker and counter increments at all 19 sampled targets and four setpoints with the 1% branch allowance and three monitor errors. The computed limits there give no accumulating counter. I then checked all 401 targets spaced by 1 mΩ from 0.100 through 0.500 Ω with a 56.5 mΩ path. At **each** voltage, 69 return less than 1 A. They span 0.225–0.249 Ω (minimum 0.72 A) and 0.391–0.434 Ω (minimum 0.76 A). The selected set changes abruptly at the edges.

I tested the literal printed current on the circuit at 5 V, LOCK on, compensation off, 10 µF with 10 mΩ ESR. The load rose from zero to 0.99999 A in 10 µs starting at 2 ms, with the V1 compliance function and 1 MΩ leakage. Bank current settled at 0.999995 A. I used 200 ns maximum step to 10.01 ms and repeated the final five 1 ms rows through the reference. All 500 frames were valid without events. Times are decisions from simulation start, with zero error unless indicated.

| Requested Ω | Function limit | Branch | Actual W | Counted W | Result |
|---|---:|---|---:|---:|---|
| 0.240 | 0.81 A | R602 | 0.136 | 1.012 | Off at 6.312 s |
| 0.249 | 0.72 A | R602 | 0.150 | 1.111 | Off at 2.444 s |
| 0.430 | 0.78 A | R603 | 0.314 | 2.208 | Off at 2.591 s |
| 0.400 | 0.93 A | R603 | 0.266 | 1.878 | Stays on. With −30 mV, 2.010 W counted and off at 7.230 s |

**Effect and smallest correction.** An ordinary listed load can lose power in seconds. This is conservative shutdown, separate from V1. After V1, publish the limit for the actual selected set, path calibration and compensation state, or take the minimum over every configuration covered by each row. Test the numbers printed for the whole interval, especially either side of every picker change.

### V4 · MEDIUM · The proposed slow-slew limit understates returned charge and voltage drop

**Location.** `DESIGN.md:198,240`, `sim/tb/tb21_reverse_detector.py:34–36,117,152–156`, `sim/REPORT.md:1889–1890`. The three downward trials use 10 µF with 5 or 10 mA and 100 µF with 200 nA. Their 34.38 µC maximum underlies the 35 µC statement.

**Evidence.** I adapted `sch_tb21_slow_5p0_3p3_10_5000.cir` to a 470 µF, 10 mΩ load drawing 450 mA, with the same supply wiring as V2. The source fell from 5 to 3.3 V from 2 to 3.7 ms. Integrating positive `i(vin0)` from 2 through 6.71 ms as in tb21 gave **42.895 µC gross return**, peak 150.9 mA. The two involved ticks had 77 and 83 flagged frames. The reference stayed in RUN. With maximum steps of 75, 100, 150, 200 and 300 ns I obtained 42.88–43.05 µC. This still meets the bench's 60 µC criterion. Gross charge counts separate reverse pulses even if forward current flows between them.

On the 0.8 → 5 V rise at 1 V/ms with 470 µF and 0.5 A, I got 0.986 A maximum, FLT_N clear of assertion, **4.882 V** at the end of the ramp and 4.940 V settled. At 1 µF and 200 nA I got 5.00182 V peak. The 3 mV figure concerns excess above the final supply. Tracking error reached 118 mV below the source at the heavy endpoint.

**Effect and smallest correction.** A user selecting a supply to absorb returned charge or estimating load headroom would rely on the wrong limits. Qualify the measured populations, separate overshoot from tracking, specify the source's sink capability and sweep both directions around the point where load current nearly balances capacitor current. Do this before seeking acceptance of V2. I have no evidence of damage on the slow ramp.

### V5 · MEDIUM · The wider timing check varies only the clock threshold

**Location.** `DESIGN.md:117–119,218,268`, `review/PCB_CHECKS.md:63–84`, `sim/tb/tb22_clock_edges.py:69–80,93–118`, `sim/REPORT.md:1938,1991–1998`. In `spread(lo,hi)`, clock times move but the earliest data crossing remains fixed at 1.35 V from the starting rail. The seven-hop result of +0.909 ns is valid for that restricted sweep. The text extends it to chips with wider thresholds. The sweep also omits the half-period transfer and MCU return.

**Limits checked.** I used the [TPC5161 timing tables, pp. 8–9](https://static.3peak.com/res/doc/ds/Datasheet_TPC5161.pdf) at nominal 3.3 V VIO, 20 pF, 3.5 to 23 ns clock-to-data, 0/0.5 ns SDI setup/hold on falling SCK. I retained 23 ns at the voltage boundary. The [SN74LV165A, §§6.7 and 6.10](https://www.ti.com/lit/ds/symlink/sn74lv165a.pdf) at 3.3 ± 0.3 V gives 1 to 18 ns at 15 pF and 6/0 ns SER setup/hold on rising SCK. The 39.0625 ns half-period clears the ADC's 5 ns minimum high and low, the 1 µs wait exceeds its 853 ns maximum conversion and 104 periods take 8.125 µs.

For the return I used [U1103](https://pcbparts.dev/mcp/datasheet/C6079) at 1.5–5.9 ns and [U1104](https://pcbparts.dev/mcp/datasheet/C151394) at 0.7–5.5 ns through 85 °C at 50 pF, 1.148 ns for the late RC term, [P2 high drive](https://docs.nordicsemi.com/r/bundle/ps_nrf54lm20a/page/elspec.html-unique_648736135) at 34/0 ns and the project's interpretation of [RXDELAY](https://docs.nordicsemi.com/r/bundle/ps_nrf54lm20a/page/spim.html-register.iftiming.rxdelay) = 3. The latter assumes one additional 128 MHz cycle, 7.8125 ns, relative to reset value 2. Verify that reference and pin configuration on hardware.

**Independent scoring.** I reran tb22, then rescored the nine SCK and 96 data cases, both polarities and all three line assumptions. For early data I used first entry into each band, for late data the last exit to a valid 0.99/2.31 V level, including the fast driver. I combined the worst data delay and clock skew across the line cases and allowed separate pin thresholds. Columns show **hold / setup margin in ns**. “Last” is the latest modeled data-line delay after launch, excluding chip delay. The MCU row retains tb22's fixed buffer and RC model and varies the clock at U910.

| Path | Series Ω | Last ns | 1.35–1.95 V | 1.15–2.15 V | 0.99–2.31 V |
|---|---:|---:|---:|---:|---:|
| U803 → U807 R832 | 2200 | 40.075 | 4.442 / 9.648 | 1.152 / 7.635 | −1.510 / 5.920 |
| U807 → U809 R833 | 1500 | 36.225 | 5.589 / 14.286 | 1.437 / 11.962 | −1.910 / 9.952 |
| U809 → U810 R834 | 1500 | 35.175 | 6.037 / 16.143 | 0.798 / 13.346 | −2.126 / 10.932 |
| U802 → U804 R835 | 2700 | 37.736 | 4.438 / 12.258 | **−0.464** / 9.751 | −3.479 / 7.455 |
| U804 → U813 R836 | 3900 | 37.432 | 3.906 / 12.529 | **−0.342** / 9.235 | −3.566 / 6.956 |
| U813 → U909 R837 | 3300 | 39.189 | 4.687 / 10.305 | 0.662 / 7.238 | −2.716 / 5.018 |
| U909 → U910 R966 | 2200 | 37.409 | 4.666 / 12.671 | 0.249 / 10.221 | −3.430 / 7.976 |
| U810 → U802 R838 | 47 | 4.075 | 39.829 / 2.124 | 37.329 / **−1.749** | 34.943 / −3.931 |
| U910 → U1104 → P2.04 | 22 | — | 0.660 / 7.847 | **−0.225** / 5.301 | −1.621 / 3.909 |

For example, R835 at the middle band gives 1 + 6.490 − 7.954 = −0.464 ns. For SDO4 in the narrow band, 39.0625 − 23 − 6 − 4.075 − 3.864 gives 2.124 ns. The bypass control took 14.45 ns to settle. I also replaced the isolated edges with three cycles at the working rate and alternating data bits, maximum step 25 ps. SDO4 settled in 4.106 ns, with +1.723 ns narrow and −2.069 ns middle-band setup. R835 and R836 middle-band hold stayed negative at −0.321 and −0.259 ns.

**Effect and smallest correction.** The claimed wider pass can hide a one-bit slip. The assumed pin capacitances, launch shapes, line impedances, delays at specified test loads and independent threshold extremes make this a sensitivity study. It establishes no actual failing chip. Widen the data threshold too, include both end paths, report the margins as conditional and screen all units cold and warm with V6 corrected. Check the actual receiving pins, phase and bit sequence before changing resistors. Slowing SCK helps setup but does little for same-edge hold.

### V6 · MEDIUM · Rule 13 can reject a good board with the channels off

**Location.** `DESIGN.md:106–119,218,234`, `plan/netlist_reviewed.txt:255,326,343,541`, `sim/tb/tb13_logic.py:6–14`. J1004.12 reaches U902.4 through 100 kΩ in RN901. U902.5 takes VTH1 from the output monitor. U902.2 drives U909.11. The pattern instruction starts with all channels off and gives no step establishing a logic threshold before driving 0101 and 1010.

**Evidence.** In the saved `tb13_dly_3p3.cir` circuit I replaced its independent 1.65 V threshold with the U210C follower, R249/C228, R255/R256/C232 and R258/R259/C234 from the channel. With the terminal discharged to 0 V I applied a 20 mV low and 3.3 V high through 100 Ω, 20 µs per level. By 3 ms, the buffer was at 9.16 mV and VTH1 at **5.07 mV**. The low reached the comparator at 22.50 mV. Both bits produced the same 3.66 mV at the register. With an ideal zero the input fell to 2.50 mV and switched, but the remaining 2.57 mV is smaller than the [LM339 full-range offset limit of 9 mV, §6.10](https://www.ti.com/lit/ds/symlink/lm339.pdf). With VOUT held at 3.3 V I got a 1.645 V threshold and the correct inverted 3.66 mV and 3.300 V outputs.

**Effect and smallest correction.** The screen could diagnose a serial timing fault where the logic input never toggled. Keep the off-state range and ADC check separate. For the logic test establish 3.3 V on each unloaded terminal, wait for the monitor to settle, verify the threshold, then apply both complementary patterns and compare the inverted bits. Exercise distinguishable words across every converter and register boundary as well. Repeat cold and warm.

### V7 · LOW · Generated summaries still mix populations and an old protection constant

**Location and evidence.**

- `sim/make_report.py:18–22,110` selects match index 2 for the 15 V result. After splitting the groups, this selects the 5 V group. I reran all ten `tb12_attach_p*.cir` cases and measured the maximum reference excess over +5VA after 30 ms. The 5 V and 15 V slow falls gave 102.091 mV at 5 V and **102.688 mV** at 15 V. `sim/REPORT.md:863–865` correctly gives 102.1 and 102.7 mV. Line 804 assigns 102 mV to 15 V, which rounds to 103 mV. The same summary's all-case 188/246 mV limits for +3V3A above +5VA and the MCU rail conflict with cold rows of 208.6/330.5 mV at lines 858–860.
- `sim/tb/tb20_firmware_rules.py:223` prints 5.5 A in `sim/REPORT.md:1578` while `fw_rules.py:33` uses 6.5 A. `sim/make_report.py:165` and `sim/REPORT.md:1395` call the 0.88 A load an overload of the resistor. Line 1447 gives 63% of rating. My original-pulse replay gave 1.316 W in the [2 W R607](https://pcbparts.dev/mcp/datasheet/C7337064). The bench uses 50 ns edges and 4.95 µs flat versus 100 ns and 5 µs in that replay. Both trip on the conservative estimate.

**Effect and smallest correction.** These statements misidentify the limiting trial and what the trip proves. Select by supply and condition, label warm and cold bounds separately, print `IPK` from the code and distinguish estimated from actual overload. Regenerate the report. The slow-fall reference values both clear 250 mV.

## Sixth-review disposition

I checked the responses in `review/RESOLUTION.md:19–31` against the changes from `c70745a0`. A repeated mechanism counts once in this review.

| ID | Status | Reason |
|---|---|---|
| U1 | **Not closed** | Both prior 100 kHz overloads now trip. Narrower peaks escape without an event on two automatically selected banks. V1. |
| U2 | **Not closed** | The longer traces establish substantial exposure, including a short outage with no disarm. The proposed envelope still needs a decision. V2 and V4. |
| U3 | Closed | R838 fixes the late recrossing. Both polarities settle within budget in the stated threshold model, including fast launch. The wider assumption is addressed under U5. |
| U4 | **Not closed** | The two former examples are above the revised table. Interior settings of the first row still trip at the listed current. V3. |
| U5 | **Not closed** | Via and gap extraction are corrected and the threshold assumption is explicit. The wider claim and production pattern test still need V5 and V6. |
| U6 | Closed | The offending J1102.3 drill is gone. The pad is connected and all paste windows clear all via drills. |
| U7 | Closed | The actual resized openings clear the sharp gauge and the finished through-gauge requirement is in the shop notes. |
| U8 | Closed | Both seat heights agree with the two compression values and the six modeled pads. |
| U9 | **Not closed** | Counts, cost and the separated tb12 result rows agree. The generated summary and a bench label still disagree with the data. V7. |

## Hard requirements since review 6

**No overall hard requirement changed status** relative to `review/ASTRA_REVIEW_6.md:158–169`. The evidence changed as follows.

| Requirement | Status and change |
|---|---|
| Two 12-step ESR banks with bypass and overload shutdown | **Not met.** Both banks remain. V1 defeats shutdown and V3 interrupts promised service. |
| 0.8–5 V inline operation and survival of reverse current | Needs hardware. V2 establishes a release risk to the connected load. V4 narrows what can be said about the proposed limit. |
| Four simultaneous channels at ≥100 ksps | Needs hardware. SDO4 now meets the assumed timing. Confirm the margins, complete 104-bit frames and sustained data rate. |
| Connector access and millable 6061-T6 case | Met in the files. The tolerance test and gauge note now support release of one set. |
| Electronics below $80 per device | Met at saved prices including the MCU. $73.9602 leaves $6.0398 before bare board, assembly and case. |

## What I verified myself

I checked the clean branch tip and used a private archive of that commit under `/tmp`, with a separate copy of the old board for comparison. I used at most 16 CPUs. I used no editor or IPC and made no new design exports. The simulations below use the committed circuit decks and model libraries in that copy. I changed stimuli, saved signals and test fixtures there only.

### Previous load replays

I used ngspice 45.2 with the project’s PSA setting, Gear, relative tolerance 0.002, the tb20 channel circuit plus R801/C802/XU803, clocks running, LOCK asserted, bypass and compensation off. I ran 10.01 ms for the first four rows and 12.01 ms for the last two, maximum step 50 ns. I integrated resistor power from 5 ms to the last whole millisecond and repeated the last five measured 1 ms rows in `fw_rules.decide` for up to 151 s. Times are calculated decisions at zero added monitor error, before control delay. I also checked ±30 mV. Long runtimes are extrapolations from periodic circuit results.

| Load | Bank at setpoint | Mean A | Resistor | Actual / counted W | Decision |
|---|---|---:|---|---:|---|
| A, 0.88 A | G7 alone, 5 V | 0.449 | R607 | 1.316 / 2.242 | Off 2.341 s |
| B, 0.66 A | G7 alone, 5 V | 0.337 | R607 | 0.740 / 1.688 | Stays on |
| U1, 3.1 A at 40% | G4/7/12, 5 V | 1.240 | R604 | 2.254 / 4.938 | Off 0.266 s |
| U1, 3.6 A at 27% | G4/7/12, 5 V | 0.972 | R604 | 2.046 / 3.904 | Off 0.402 s |
| U4, 0.240–0.798 A | 3 Ω, 4.2 V | 0.519 | R606 | 0.861 / 1.907 | Off 115.948 s |
| U4, 0.270–0.990 A | 0.75 Ω, 5 V | 0.630 | R604 | 0.309 / 2.588 | Off 1.162 s |

A and B used 10 µF in series with 2 Ω, 100 kHz, 5 µs flat, 100 ns edges and starts at 2.0000 and 2.0045 ms respectively. U1 used 1 nF with 10 mΩ, 100 kHz, 50 ns edges, 3.95 or 2.65 µs flat. Both still tripped by 0.437 s across the error cases. U4 used 10 µF with 10 mΩ and 1 kHz, 1 µs edges, 499 µs flat. The new limits for those U4 cases are 0.50 and 0.40 A. With the prior −20 mV error, the second U4 load now trips at 1.010 s. In separate 20 kHz checks at 50% duty with 1 nF, I got no trip at the revised means. At 5 V I used 0–0.80 A at 0.75 Ω and 0–0.82 A at 3 Ω. At 4.2 V I used 0–1.00 A at 3 Ω. The failing interior points are in V3.

### Board, copper and assembly

- I ran KiCad CLI 10.99.0-bp.17.4 ERC and DRC on the canonical project copy, including schematic parity and all track errors, without refill. Zero reported errors, warnings, unconnected items or parity differences under the configured rules. Ignored checks stayed ignored. I verified all 22 entries in `SHA256SUMS`.
- Only R838 and R835 changed in the footprint comparison. I checked `adc.kicad_sch:19556,31956`, `plan/netlist_reviewed.txt:41–42,685,694`, board pads, copper and assembly files. U810.7 → R838.1 and R838.2 → U802.10 form the split SDO4. U802.9 → R835.1 and R835.2 → U804.10 form the next link. The parts are [0402WGF470JTCE, 47 Ω](https://pcbparts.dev/mcp/datasheet/C25118) at (230.85, 47.45), 180°, and [0402WGF2701TCE, 2.7 kΩ](https://pcbparts.dev/mcp/datasheet/C25885) at (134.20, 46.45), 0°. Both are 1% 0402. Local front copper clearance to a different net was at least 0.180 and 0.214 mm respectively to the displayed precision. The two new vias at (230.35, 46.75) and (231.35, 46.75) had 0.2005 mm to ground.
- I matched all 3,320 listed pins on 712 nets to the PCB. The rest comprise 67 single-pin nets and 44 test points. I reconstructed the released four copper layers from aperture flashes, strokes and filled regions, joined intersecting polygons and connected plated hole centers across layers. I used the PCB's transformed pad positions to assign the resulting groups independently of Gerber net tags. All 3,607 named pad entries landed on copper. **779 nets mapped one-to-one to 779 connected groups containing pads**, no open or short. This geometric test approximates curves with polygons. The board outline closes at 238 × 135 mm. Minimum trace width was 0.15 mm. All 2,724 vias drill 0.30 mm, 971 in 0.50 mm and 1,753 in 0.60 mm lands. Minimum nominal ring is 0.10 mm. These clear the checked fab profile on the specified four-layer 1.6 mm build.
- The drill files matched 2,807 plated holes or slots including vias and 8 unplated holes by center and tool. J1102.3 at (227.30, 50.12) remains GND. The drill at (227.20, 50.18) was removed. The nearest remaining GND via at (229.80, 50.20) clears the paste and mask apertures by 1.15 mm from its drill edge. I intersected all via drill disks with 3,555 front paste, 3,615 front mask and 94 back mask openings. **Zero under paste, nine in front mask, zero in back mask.** Only the documented U1101 array is exposed. Its 16 paste windows cover 61.86% of 4.7 × 4.7 mm and leave 0.104 mm nominal to the nearest drill. This verifies the artwork. Solder wicking still warrants the order condition.
- I expanded `bom.csv` by reference and matched it to the schematic instances, board, `mfg/bom/quad_power_profiler_bom.csv` and `positions.csv`. Quantities, MPNs, makers, part identifiers, values, footprints, X, inverted Y, rotations modulo 360° and top side agree. **1,072 placements exactly once on 144 BOM lines**. The other 54 footprints are 44 test points, seven holes and three fiducials. Repricing from the saved tiers at 1/2/5/10/100 units gave $73.9602 / $72.6076 / $67.0169 / $61.2216 / $49.4359 each. Saved stock covers five sets on 143 lines. U1101 is the sole exception.

### Clock extraction and regeneration

I reran `plan/clock_lines.py` on the copy and compared its JSON byte for byte with the released model. I counted the routed lengths and via locations against the board. ADC_SCK is 185.396 mm with 15 changes of layer, CNV 171.164 mm with 15, RCLK 203.204 mm with 13. The last uses 12 physical vias because (196.10, 58.50) connects F.Cu, In2.Cu and B.Cu. Longest continuous gaps in neighboring copper were 6.00, 1.44 and 7.59 mm respectively in the extraction. SDO4 runs 13.709 mm with two vias before R838 and 102.023 mm with two more after it. The latter includes a 41.44 mm gap. The new resistor is on the driver side of most of the run.

All 57 tb22 checks reproduced, including 1.504 ns common-threshold CNV spread and 6.288 ns over the narrow band. V5 adds independent scoring. I also regenerated `sim/REPORT.md` from the copied results and matched the committed report byte for byte. I counted 2,168 passing entries across 31 result tables, 1,419 for channel 1 and shared circuits and 749 for channel 4. This checks the saved results and generator. I reran selected circuits as detailed here.

### Case and order notes

- I read the released board, shell, base and hardware STEPs in FreeCAD. The board and shell STEP payloads in `mech/enclosure_assembly.sc` match the standalone files byte for byte. Shell and base are each one valid solid, 248 × 142.5 mm, heights 25.2 and 3.5 mm, volumes 174.3162 and 119.1873 cm³. They match the shop files. The assembly uses X = board x − 30, Y = 165 − board y, Z up from the board underside.
- I reran `mech/checks/fit.py` in five shards, including 1,130 board bodies and 35 hardware solids, and checked the PCB slab separately. No unintended volume intersections. The 34 hardware contacts were at the gap pads. Smallest component clearance to the shell was 0.300 mm. R838 had 11.198 mm. The exported substrate alone ends at Z 1.5162, leaving 0.0838 mm to the boss plane. For the seated board I used the 1.6 mm assembly reference, with no credit for this modeling gap.
- I checked the straight window faces and arcs. The four R1.6 openings measure 16.8 × 6.4 mm from Z 1.00 to 7.40, centered at X 53.52, 110.72, 167.92 and 225.12. Their Z center of 4.20 intentionally differs from the mating gauge center of 4.14. `mech/enclosure_shell.fab.json:9–17` specifies a cutter up to 3 mm and a sharp 15.24 × 5.08 mm through gauge after finishing, located from the boss seats and threads. With the seats at Z 1.60, the gauge center is 2.54 mm above them. I got **0.307 mm** nominal and **0.137 mm** worst tested clearance at all four. The test adds 0.1 mm to width and height and shifts the gauge by ±0.0708 mm in both axes in all four combinations. The two USB gauges gave 0.284 and 0.114 mm. The physical through test controls finished corner shape.
- Seven Ø2.5 mm pilot bores run from Z 1.60 to 10.60. The notes call for M3 × 0.5 threads 7 mm deep, all threads masked and the three rear seats masked at X 4, 72.5 and 234, Y 131. The four FET pad seats are at Z 3.50 and the two bank seats at 3.35, over modeled tops at about 2.20. Gaps of 1.30 and 1.15 mm compress a 1.5 mm pad by 13.3% and 23.3%. This agrees with `mech/ENCLOSURE.md` and the hardware model.

## Evidence limits and first-article measurements

**Read only or inferred.** I used the supplied approvals and the operating rules, saved stock and price data, drawings, shop notes and the recorded insertion-path result. I did not repeat the insertion search, other unchanged closed checks, the entire simulation suite or live sourcing. I did not re-export the schematic to establish fresh SPICE pin mappings. Circuit conclusions are conditional on the committed models. I excluded unsuccessful solver runs, including the 50 ns and tighter-tolerance 100 ns V4 refinements and a tighter-tolerance 10 nH V1 trial. I used complete runs for the reported time windows. Nothing was ordered, sent to a supplier or uploaded.

**To measure.** Use a current-limited fixture and pulse-rated loads. Check branch voltage and true energy against the task and actual strobe on both banks through cutoff, including interrupted task execution. Record input, output, both U214 inputs, reverse charge, output decay and recovery with the intended wiring and source. Verify all 104 bits with distinct channel inputs, near and far clocks, both SDO4 ends and the MCU sampling phase across temperature. Confirm four simultaneous 100 ksps streams. Keep the power-up, calibration, closed-case temperature, pad witness, isolation, cable-fit and solder checks in `mfg/ORDER.md:46–59`. These measurements do not remove the need for the pre-order decisions above.
