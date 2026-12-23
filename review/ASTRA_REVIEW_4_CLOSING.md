# Fourth review closing check · Four-channel power profiler

22 December 2026 · Schematic, protection rules and simulation

**Hold release. Two BLOCKING findings.** The reference firmware can leave a 1 W branch dissipating 1.386 W indefinitely (S4) and can shut down a healthy 0.599 W load after 50 consecutive low estimates (S5). Both failures occur with valid readings and a running protection task.

**Routing priority.** Keep the ADC reference clamp supply (S1), the four U214 input networks (S2) and the four event stretchers (S3) open for changes. S1 may require a local supply net and two parts. The first trials for S2 and S3 change values on existing footprints. Neither blocker requires a net change on the evidence below. I found no reason to change the new headers, mounting holes or MCU.

| BLOCKING | HIGH | MEDIUM | LOW | Total |
|---:|---:|---:|---:|---:|
| 2 | 3 | 4 | 1 | 10 |

Counts cover the S findings once, including unresolved aspects of the Q findings. HIGH here means a consequential risk with a specific model or tolerance dependency. The tests do not demonstrate physical damage. Pin numbers are package pins. Channel 1 examples repeat in the 300s, 400s and 500s. Bank 1 examples repeat in the 700s.

## Findings affecting parts or nets

### S1 · HIGH · The ADC reference clamp can lose control on a 5 V-only unplug

**Component or net change likely.** U814.8 and R828.1 take +12VA from U1204.3. U814.3 sees VREF_ADC / 3, U814.2 sees 10/32 of +5VA. Releasing U814.1 lets R828 drive Q801.1 and discharge the four reference capacitors through R829 and Q801.3–2. The [LM393 input range and note 8](https://www.onsemi.com/pdf/datasheet/lm393-d.pdf#page=3) require at least one input in range for assured overrange behavior. At the nominal crossover, both inputs are 1.365 V. The over-temperature supply requirement there is about 3.365 V. The [TPC5161 absolute maximum](https://static.3peak.com/res/doc/ds/Datasheet_TPC5161.pdf#page=5) is 300 mV from REF to VDD, pins 1 and 2 of U803, U807, U809 and U810.

The original unplug cases reach 15 V before removal. I repeated tb12 with a host, 0 °C, power input staying at 5 V, no channel power, MC_OE low and unplug at 60 ms. This covers a permitted fallback or removal before negotiation. I kept D801 and the bench's adverse comparator behavior (output sinks if both inputs exceed VCC − 2 V). I compared the normal regulator model with the bench’s K_L78M12_DO dropout model.

| Conditions | +12VA before removal | Peak REF − VDD over full run | Time over 300 mV |
|---|---:|---:|---:|
| Idle, nominal capacitors, normal regulator model | 3.701 V | 76.4 mV | 0 |
| Idle, nominal capacitors, dropout model | 2.932 V | 303.6 mV | 1.635 ms |
| Dropout model, +5VA capacitors ×0.8, +3V3A ×1.1, +5VA load term 25 mA | 2.929 V | 317.8 mV | 1.929 ms |

In the last case the lower input missed common mode by 431 mV as +5VA crossed 4.37 V. At peak, REF was 3.879 V, VDD 3.561 V and Q801.1 only 1.52 mV. Reducing the maximum step from 5 to 2 µs and relative tolerance from 0.001 to 0.0003 gave 317.84 mV again. With the ordinary regulator model at 4.75 V input and the existing 7 mA rail load kept active down to 2 V, I also obtained 303.6 mV. Behavior of the regulator far below regulation and the actual comparator output there remain uncertain.

**Correction.** Keep U814 and its gate pull-up powered through the dump. In the last table case I moved U814.8, R828.1 and C836.1 together to a local rail fed from +5VA through a 1N4148 model, with 22 µF effective to ground and a 2 kΩ extra test load. This gave 4.044 V at the crossover and 6.6 mV maximum REF excess after unplug. A direct +5VA connection alone left only 1.9 mV margin in this case and reached 331.2 mV excess on the cold 15 V full-load unplug. The reservoir trial limited the latter to 85.3 mV over the full run. Qualify the reservoir, diode inrush, comparator current and gate drive across rail orders, including slow power loss and replug, before choosing values.

### S2 · HIGH · The fitted fast detector can assert reverse with a forward load

**Component values affected on all four channels.** XML, SPICE and the parts list agree on **47 kΩ** for R297/R397/R497/R597. R297.1 goes to U202.1 (A1O, buffered VSNS), R297.2 to U214.2 and D214.1. The direct fast path is VSNS through R296 and C244. U214.3 and D214.2 have R298 = 10 kΩ to VREG, R295 = 1.2 MΩ to +12VA, plus the R294/C245 path. D214.3 and U214.8 share +5VA. The 10 kΩ/10 kΩ pair in the change summary is absent.

At 3.3 V the bias is 8.7 V / 121 = 71.90 mV. Equal reverse leakage in the two D214 junctions subtracts approximately (47 kΩ − 9.917 kΩ) × I. **1.94 µA per side cancels the bias.** In a settled 3.3 V ammeter with 200 nA and 1 µF, the supplied models gave +64.69 mV differential at 27 °C. At 45 °C after 5 ms it was −31.02 mV, REV_N was 43.9 mV, EVT 3.30 V and AMM_G 2.1 mV. U204.11→10 and Q219.1→3 disable the input pair. At 27 °C adding 2 µA per junction to the model reproduced the false trip. Changing just R297 to 10 kΩ in that experiment gave +71.93 mV and AMM_G 11.84 V.

The [BAT54C data sheet, table 7 and figure 2](https://assets.nexperia.com/documents/data-sheet/BAT54C.pdf#page=3) gives a 25 °C limit at 25 V and typical curves. It does not establish the matched, warm leakage here. The model's temperature extrapolation is a sensitivity test. The risk also affects the stated 50–105 mV window. tb21 measures resting differential, and its only 5 V test uses **+12.6 V** and reduced R295. At nominal rails I measured 48.31 mV resting differential. In an isolated exported U214 stage with A1O following VSNS and VSNS rising 150 mV in 1 µs from VREG = 5 V, REV_N crossed 1.65 V when VSNS exceeded VREG by 57.8 mV at 27 °C and 36.9 mV at 45 °C.

**Correction.** Start by matching R297 to the approximately 10 kΩ positive input impedance, keeping its buffered connection. Bound leakage mismatch and forward conduction near +5VA, then tune the bias or use a qualified lower-leakage clamp. At 5 V and 45 °C the isolated stage still tripped at 36.4 mV with 10 kΩ. Measure actual trip and release versus slew, rail extremes and temperature. Include common-mode recovery. In my 0.8→5 V, 0.5 µH, 10 µF replay both pins exceeded the [AiP3206](https://pcbparts.dev/mcp/datasheet/C52994643) VCC + 0.2 V operating boundary together for 3.03 µs at 27 °C and 88.5 µs of the first 100 µs at 0 °C. The cold peak of 5.304 V is inside the 5.5 V absolute limit. The compact comparator continues comparing outside its guaranteed range.

### S3 · HIGH · The 75 ns event test omits most of the REV_N load

**Likely value changes to C240/R290 on each channel.** U208.14 and U214.1 share REV_N with R267.2, D211.2, U204.11 and U206/U207 pins 1 and 8. D211.3 discharges C240 at U204.13. U204.12 feeds U813.11. Each K_UCC27524 wrapper puts 20 pF on **each** enable and each GDRV adds 200 kΩ to +12VA. The four enables alone give 80 pF and 50 kΩ. tb19 gives the entire line 20 pF.

I replayed the weak REV_N case at 27 °C with 346.5 pF, 217.8 kΩ, 3.33 V, 3.5 µA, 56.3 Ω limited to 35 mA and 0.61/1.22 V thresholds. I replaced the line capacitor with the two exported driver models and an estimated 13.5 pF for the two comparator outputs and U204 input (5 + 5 + 3.5 pF). I checked the same 40 phases and setup/hold window.

| Stimulus | EVT_RC minimum across phases | Missed |
|---|---:|---:|
| Original tb19, 75 ns | 0.536 V | 0/40 |
| Loaded, 75 ns | 0.621–0.622 V | **40/40** |
| Loaded, 104 ns | 0.491–0.492 V | 0/40 |

In the tested full-channel cases the longer exclusion window works when capture succeeds. I replayed the eight 3 µs source-reversal phases of tb17 with the weak sinks, high capacitor tolerance, 30 pF EVT load and low Schmitt thresholds together. At phase 3.75 µs the flags were at +10 and +20 µs. The old two-following-sample rule accepted the +70 µs reading with 8.39% error. Rejecting five following samples excluded it. The maximum accepted error across those eight phases was 1.76%.

**Correction.** Keep the five-sample rule and include the real loads in tb19 in both polarities of leakage. A trial 220 pF / 330 kΩ caught 40/40 at 0 °C with the same weak sink, +5% capacitance, −1% resistance and zero added leakage, with 17.79 µs minimum high time. Verify hot release, actual thresholds, minimum loaded comparator pulse and back-to-back events before freezing it. No missed event was demonstrated in the supplied full-channel waveforms.

## Findings in protection, verification and documentation

### S4 · BLOCKING · Rule 12 misses a sustained overload on a 1 W branch

**No component or net change required.** U209.7 drives Q210.1 and Q210.3 pulls U201.1 low via R257.2–1, locking range 5. U601.11 through RN602.4–5 turns on Q608.1. Current goes from VSNS1 through R607.2–1 and Q608.3–2 to VISO1, then through the output pair from Q213.5 to Q214.5. U209.11 controls OUT_EN, with OUTG at both gates .4. R607 and R707 are [6.2 Ω, 1 W parts](https://pcbparts.dev/mcp/datasheet/C406924). U205.1 feeds the current channel through R801 and C802 to U803.3. Bank 2 uses U701.11, RN702.4–5, Q708 and U807.3.

**Reproduction for S4 and S5.** Start the exported channel in settled 5 V source mode, only G7 selected, LOCK high, BCOMP low, clocks running, 10 µF with 10 mΩ ESR at the terminal. Run 60 ms with 1 µs maximum step and relative tolerance 0.001. Use the tb20 pulse load's low-voltage roll-off, a 1 MΩ parallel load and the following two sets of parameters. Sample with `fw.ticks(d,current,rng,reff,phase=phase_s)` then call `fw.decide(fw.Source(5,(7,),False),rows)`. Phase is the protection tick offset from simulation time zero. The current grid remains fixed.

```spice
Vcx cx 0 PULSE(0 1 2005u 1u 1u {width} 1000u)
Bpx out 0 I=V(cx)*{amps}*0.5*(1+tanh((V(out)-0.2)*30))+V(out)*1e-6
```

| Case | amps | width | Phase | R607 mean power | Minimum VOUT | Reference decision |
|---|---:|---:|---:|---:|---:|---|
| S4 | 0.74 | 470 µs | 0 | 1.38624 W | 0.356 V | Runs on |
| S5 | 0.60 | 330 µs | 380 µs | 0.59943 W | 1.246 V | Cuts off at 51.38 ms |

Between 5 and 59 ms, **5,399 of 5,399 interior frames** passed in each case. For S4, bank current averaged 0.34854 A with 0.47285 A RMS. I integrated the squared voltage across R607 divided by 6.2 Ω. The result exceeds the rating by 39%. The rule's 0.4 J threshold above 0.9 W would be reached in approximately 0.823 s at this duty cycle.

`ticks` averages current over a millisecond. `Source.tick` then squares that average to estimate dissipation. The sampled mean of 0.35845 A gives (0.35845 × 6.2167)² / 6.2 = **0.801 W**. The energy counter cannot grow at this estimate. The other protections stay clear and the task can continue feeding the watchdog. Replaying the last 40 ms of measured rows 100 times added four seconds of decisions without a trip. This was a digital replay of the periodic load. A separate switched 0.30 Ω load, high for 400 µs per millisecond, gave 1.527 W actual and 0.808 W estimated.

**Correction.** At every 10 µs frame, split current among enabled branches using their calibrated conductances including switches. Accumulate each resistor's I²R and sum the powers for the bank **before** averaging. Bound energy during missing frames, preserve thermal history across brief restarts and allow for gain error, missed pulses and physical cutoff delay. Add both cases to tb20 over tick phase and include parallel branches.

I repeated both cases for 8 ms including the tb17 sampling switch, R801 = 100 Ω and C802 = 2.2 nF. I sampled U803.3 5 ns before CNV, rounded to 62.5 µV and used nominal range-5 conversion. Over 5–8 ms, averaging I² × 6.2 gave **1.466 W and 0.634 W** respectively. This separated the two cases even before gain calibration. EVT stayed low throughout that window.

### S5 · BLOCKING · Rule 9 switches off a healthy pulsed load

**No component or net change required.** R249.1 at VOUT1 feeds U210.10 through 1 MΩ with C228 = 100 pF. U210.8–9 drives R258/R259 (30 kΩ / 10 kΩ) and C234 = 10 nF at U1101.10. Channel 2 uses U1101.9. The voltage has two filter time constants of about 100 and 75 µs. The software adds a drop calculated from the preceding **1 ms mean** at U803.3 to a single reading of this filtered voltage.

In S5, VREG stayed at **4.9790–5.0137 V** in the measurement window. At 380 µs phase, 4 × VMON was 1.89651 V. Adding 0.204255 A × (6.2167 + 0.048248 + 0.0082) Ω reconstructs only **3.1776 V**, below the 3.75 V threshold on every settled tick. The reference declared “regulator collapsed” during the 60 ms run, without replay. Phases 330 and 450 µs also tripped. Phases 0 and 600 µs ran on. The DUT stayed well above the 0.25 V short threshold, and neither the peak current nor the mean resistor power requires cutoff.

**Correction.** Align the estimated drop with VMON at its sampling instant. For example, at each frame pass the calculated path drop through two filters with the measured monitor time constants. For each stage use `y = a*y_prev + (1-a)*x`, with `a = exp(-10 µs/τ)`. In the 8 ms ADC trial this reconstructed 4.944–5.169 V across the sampled phases of the healthy pulse over 5–8 ms. Keep the separate power calculation in S4. Test true collapse, charging, filter tolerances, invalid samples and phase drift as well as steady loads.

### S6 · MEDIUM · Ammeter qualification and reconnect are tested separately

**No component or net change proposed.** U1101.10/.9/.8/.7 see the four terminals. VIN1 at Q203.5 and AMM_G at U213.7 have no direct MCU readback. EVT1 does arrive from U204.12 at U813.11. The relevant controls are U209.4/.5/.6/.11 (SRC, AMM, BUCK, OUT) and U808.6 (DAC).

- Both tb20 loss tests at 200 nA use **10 µF**. The 127 and 755 ms results correspond to 0.8 and 5 V. DESIGN rule 7 attributes the difference to 1 and 10 µF. Repeating the high-impedance disconnect at 2 ms with 1 µF and the same +2% monitor gain gave **80 and 486 ms**. Larger loads of stored charge can take longer still.
- In the no-supply startup test I precharged a 470 µF DUT to 3.3 V with a 200 nA load, opened VIN by 1.001 µs, added SRC alone from 1 to 2 ms and kept tb20's AMM/OUT edge at 2 ms and DAC ramp at 3–13 ms. At 18 ms the reference was in **run** with VIN = 17 mV, VOUT = 3.232 V, VMON = 0.8082 V and EVT = 3.30 V. AMM_G was only 1.41 mV. This challenges the missing-supply claim, even though rule 7 requires the operator to confirm supply presence. It demonstrates false qualification of the terminal, without establishing sustained conduction.
- At a 1 ms tick, `Ammeter.tick` returns one path bit and DAC fractions 0, 0.1, …, 1. Rule 7 requires steps ≤0.01. tb20 drives an independent continuous ramp and omits SRC preparation. The reference has no EVT input or rule 8a state. tb21 forces one restart at 3.2 ms, holds AMM with OUT off and the DAC near zero for an additional 1 ms after preparing, ramps for 10 ms and asserts OUT at 25.7 ms. At 10 µA the flag returns. No decision chooses the next retry or arbitrates it against loss.

**Correction.** Describe the terminal threshold and its discharge dependence explicitly. Keep the disarm requirement. Implement separate control words for preparation, running and reconnecting, and a DAC scheduler with at least 100 increments in 10 ms. Give disarm, fault and latched loss priority over retries. Require fresh confirmation when a precharged start cannot be qualified. Drive tb20/tb21 from these decisions, including two 25 ms retries, loss during retry, a precharged DUT and return before and after cutoff. Document the extra zero hold if intended.

### S7 · MEDIUM · The claimed weak-supply operating point can inhibit at normal tolerances

**No component or net change if the supported envelope is qualified or narrowed.** U1204.1 = VSYS, .2/tab = GND, .3 = +12VA. The [L78M12C limits, table 12](https://www.st.com/resource/en/datasheet/l78m.pdf#page=12) give 11.4–12.6 V for 14.5–27 V in and 5–350 mA out. The 2 V dropout is typical. The thermal arithmetic now works. At 120 mA with 6 mA ground current, (15.75 − 11.4) × 0.12 + 15.75 × 0.006 = 0.6165 W.

The tb12 14.25 V, 0.25 Ω cable and 2.5 V dropout case gave **13.5821 V at VSYS and 11.0652 V at +12VA** at 105 ms. Its nominal supervisor passed. I set R1216 = 101 kΩ (+1%), R1217 = 10.395 kΩ (−1%) and adjusted the U1206 model to give 3.33257 V at .5 (+0.99%). U1208.5 fell to 1.03279 V against a pre-trip U1208.4 reference of 1.03498 V at 85 ms. By 105 ms, feedback through R1222 raised .4 to 1.05756 V, ANA_PG at .2 was 0.77 mV and U1105.4 was 3.309 V, disabling the drivers. This test keeps the modeled load applied.

**Correction.** Mark 11.07 V and 0.2 V margin as one simulation result. State the minimum loaded VSYS and supported cable/load combination for guaranteed operation, or qualify dropout and both supervisor thresholds across temperature and tolerance. Include load removal and rearm. The observed response was protective shutdown.

### S8 · MEDIUM · The protection task counts frames that rule 14 rejects

**No component or net change.** U201.12–15 (R5_N through R2_N) feed U802.14–11. U803.3 supplies the current reading and U813.11 the event flag. `bench.rng` counts low bits, losing pattern identity. `fw_rules.frames` applies the corrected flag window and an upper voltage check. It omits the lower endpoint and adjacent-range tests.

I supplied 202 points at 10 µs spacing with EVT low. All **201/201** frames passed in each of three independent tests. Invalid tag 1101 at INA = 1 V decoded as range 2. Alternating 1000 and 0000 at 1 V passed despite a change at every frame. Tag 0000 at INA = 0 passed as **−81.8 mA**. Such data can defeat the rule 12 missing-data fallback. S4 and S5 use a stable legal range and interior codes.

**Correction.** Validate the raw four-bit pattern, both converter endpoints and both neighboring tags. Share the same validity mask with the host, allow one frame of look-ahead across tick boundaries and test the 50% validity and 50 ms shutdown boundaries.

### S9 · MEDIUM · The calibration procedure still gives two different output states for ranges 2–5

**No component or net change.** Rule 16.1 requires U209.11 high for an unloaded terminal zero on every range. The hold instructions then say to open OUT_EN after forcing the range with current, with no loaded channel allowed during the pause. CAL drives U209.4/.5/.6/.11 = 1/0/1/0. RCLK at U201/U301/U401/U501 pin 11 and DNSTB are shared.

tb14 computes ten terminal zeros with leakage enabled and only two isolated baselines, both on range 1. At 5 V its 10 nA upper leakage assumption corresponds to about 8.1 range-1 codes or 0.61 range-2 code (75.8 Ω × 50.67 × 10 nA / 62.5 µV). Opening the output changes the quantity being calibrated.

**Correction.** Separate terminal and isolated operations. For ranges 2–5 specify a fixture sequence that establishes the tag and synchronizes removal of the forcing current with the clock freeze, leaving OUT_EN high for terminal zero. Keep other channels safe, check tags throughout, invalidate ordinary data until 50 µs after restart and specify the held gain measurement. Use CAL for the two isolated readings only, exiting through off. For every rule 17 refresh use `Zfactory + ISO_now − ISO_factory` at each endpoint before interpolation. Adding the factory-relative delta repeatedly to a previously corrected value would double-count drift.

### S10 · LOW · The overview still quotes older test results

**Documentation only, no component or net change.** DESIGN lists 1,037 parts versus 1,057 excluding holes. For the range-5 path Q209.5–R254.1, tb14 gives a minimum current limit of **1.240 A**. For the range-1 measurement at U803.3 it gives a calibrated 99th-percentile error of **2.922% at 200 nA**. The overview quotes 1.26 A and 2.88%. The full-load port current at J1201.A4/A9/B4/B9 is **2.122 A** in tb12 versus 2.06 A in DESIGN. With all four outputs driven at Q214/Q314/Q414/Q514 pin 5 while unpowered, tb08 gives **30.05 mV** on U1204.3 versus the stated 29 mV bound.

Two test labels also need attention. Rule 14 says 16–100 µs for EVT, while tb19 measures 14.48 µs minimum. The tb12 “when the clocks stop” metric still uses U1208.14 crossing 0.8 V. On my cold unplug PG_N crossed 0.8 V about 182.02 µs after removal and PG_BUF at U1103.1/.19 crossed half-rail around 182.44 µs. The newer bad-rail assertion already uses PG_BUF.

**Correction.** Use PG_BUF plus output-disable delay for the clock estimate. Update the flag duration after S3. Refresh the overview from the matching check rows, distinguish modeled extrema from guarantees and state the parts-count convention. None of these differences alone breaks the current or accuracy target.

## Disposition of the eleven findings

**4 closed, 6 partly, 1 open.** Closed refers to the specific failure in review 4. Partly means that a tested correction works for some cases and a material gap remains. Q2 stays open because the replacement rule still fails its original permitted-load requirement.

| ID | Status | Independent check and remaining scope |
|---|---|---|
| Q1 | closed | C244/C245 (1 nF each) block DC through R296/R294 (1 kΩ each). R295 + R298 now supply (12 − 0.8) / 1.21 MΩ = **9.26 µA** against about 65.69 µA consumed by R224/229, R241/245, R278/279 and R281/282. With 12.6 V, R295 −1%, loads +1%, 1 µF each side, 200 nA and a non-sinking supply, tb21 drew **54.99 µA from VIN** in both direct and bypass paths over 50–100 ms. VIN stayed below the setting after 1 ms. |
| Q2 | open | tb20 left the 100 Ω divider, 12 Ω divider and 220 Ω / 470 µF charge enabled. The 3.3, 6.2 and 12 Ω shorts reached the control word in 217, 126 and 318 ms. Even 318 + 100 ms watchdog + 0.3604 ms release tail is under 0.5 s for those cases. Active cutoff tail was ≤69.54 µs. S4 and S5 expose opposite errors on shorter pulses. S8 affects the missing-data fallback. |
| Q3 | partly | D214.1/.2 clamp U214.2/.3 to +5VA via D214.3, with C243 = 100 nF. tb21 peaked at **5.222 V** on the live steps and 211.8 mV over the rail on split power-down. tb08's fast input tests returned at most 0.01952 µC through the input pair in 20 µs. The common-mode and loaded trip checks in S2 still fail. |
| Q4 | closed | D1103.1/.2 clamp U1101.13/.14 to +3V3 at .3. R810/811 are 4.7 kΩ to +3V3A. Q803/804.1 are on that rail and .2 face the MCU. Despite 330.5 mV rail separation, cold SCL/SDA excess was **223.5 mV**, below 300 mV. I added D1103 to the isolated tb10 bus deck. At 400 kHz and 40 pF each side, SDA 30–70% rises were 175.6/252.0 ns at MCU/DAC for a low driven from either side. With +3V3A and +5VA unpowered in this deck, DAC SDA excess was 0.051 mV with internal pulls off and **285.9 mV** with erroneous 11 kΩ pulls. Keep the internal pulls disabled and include D1103 in the bus regression. |
| Q5 | partly | R825/R831 = 20/10 kΩ and R826/R827 = 22/10 kΩ cross at **4.369 V** for 4.096 V REF. In a cold full-load unplug after 15 V the lower input had 1.510 V common-mode margin as Q801.1 crossed 1.5 V. Peak R829 current was 0.585 A. The normal tb12 matrix peaked at 79 mV REF excess. S1 exceeds 300 mV without the 15 V contract. |
| Q6 | partly | I reproduced 3–45 ms ordinary losses, 71.43 mV margin over the 0.60 V threshold at 0.8 V / 1 A with −2% gain and no trips on the four capacitor insertions. Six lead-return replays after cutoff drew <0.001 mA through the output. A forced reconnect restored 1 mA at 0.8, 3.3 and 5 V with at most 3.642 A supply peak. S6 covers the missing combined decision and the light-load bounds. |
| Q7 | partly | R290 × C240 = 72.6 µs. tb19 as supplied missed **0/960**, with 14.48 µs minimum sure high. The 56 tb17 event cases gave 80 pulses, shortest 103.7 ns, none missed, maximum accepted error 1.737% and at most 12 rejected readings. Five prior flags fix the known tail. S3 shows the 75 ns load gap. S8 concerns frame validity. |
| Q8 | partly | tb12 totals 102.2 mA against 120 mA and gives 0.6061 V maximum reverse differential across U1204. The 0.62 W budget checks out. The weak-charger margin disappears in S7. |
| Q9 | closed | U1208.14 now drives U1105.2. U1105.4 alone drives U1103.1/.19, with U1105.5 bypassed by C1112.1 (100 nF) on +3V3A. With 1 µs input ramps at 3.3 V, a 50 ps step and 10/40 pF loads, I measured 0.8–2 V rise/fall slopes of **2.21/3.04 and 2.75/3.54 ns/V** against the [10 ns/V limit](https://pcbparts.dev/mcp/datasheet/C6079). tb12 found 0 µs of bad-rail enable after startup. The 2.118 µs wake pulse occurred with +12VA at most 3.479 V. This verifies the modeled enable input. Actual U1103 high-impedance timing remains a bench check. |
| Q10 | partly | tb14 uses separate initial and refreshed isolated readings at both endpoints. Across 3,000 modeled channels at 200 nA and 10 K change the original 99th-percentile error was **34.42 nA** and the largest refreshed error **19.21 nA**. The arithmetic is reproducible. S9 concerns taking the factory readings. Leakage and die-to-input temperature tracking remain assumptions. |
| Q11 | closed | The named corrections are present. R249 is in series at U210.10. R605 and R639 carry 1.35² × 0.75 = **1.367 W each**. tb08 reads R1225 = 150 Ω from the export. tb14 uses 8.5 mΩ. tb12 gives 81.5 µF and 5.286 A. U803.6 in the tb17 event deck is high 9.2 µs, covering 1 + 104/12.8 = 9.125 µs. S10 tracks other stale summary figures. |

## Connector and replication checks

All **48 header contacts** matched the requested mapping. J1004, J1009, J1014 and J1019 are each a horizontal 2 × 6, 2.54 mm header. On each, pins 11/9 reach that channel's VIN, 7/5/4/2 reach GND, 3/1 reach VOUT and 12/10/8/6 reach D0/D1/D2/D3 in order. I followed all 16 digital lines to RN901/903/905/907 pins 1–4 and U901/903/905/907 pins 1/3/4/6. H1–H4 have unpadded 3.2 mm hole footprints and no net pins. H5–H7 have top/bottom pad footprints with pin 1 on GND. These checks establish schematic intent only. Mechanical orientation and case contact are outside this check.

## Verification record

- I used a scratch snapshot and the specified KiCad CLI 10.99.0-bp.17.4 on the top sheet for XML and SPICE netlist export and schematic ERC. **0 errors, 0 warnings** with the project's four ignored categories (single global label, four-way junction, SPICE model issue and footprint filter). The eight schematic files, project settings, reviewed documents, bench code and model files matched the source at the final comparison.
- The scratch run of `boards/quad_power_profiler/plan/check_all.py` matched **700 connected nets and 3,289 pins** with no global labels. Four copies of 189 channel parts matched, allowing for the direct VSNS–VISO joins on channels 3 and 4. The two banks matched at 34 parts and 48 local nets each. XML contained 1,064 references including the seven holes. U1101 remains NRF54LM20A-QGAA-R7.
- In the scratch copy, `sim/run_suite.sh` with ngspice 45.2 reproduced tb08 (135 checks), tb10 (41), tb12 (69), tb14 (40), tb19 (5), tb20 (71) and tb21 (56). **417/417** passed and matched the archived CSV rows. The power-down and event sections of tb17 (`QPP_PART=ed`) passed **13/13** more. This is a focused channel 1 and shared-circuit rerun of **430 checks**. The additional experiments above are separate.
- I excluded PCB layout, stock and the eight approved simplifications. I checked model assignments in the SPICE export against the generated decks. The live simulator’s separate model listing was unavailable during editing. The tests use the supplied compact models and Python reference, with no bench measurements or executing MCU firmware. All proposed changes are trials or recommendations. The schematic and project simulation sources remain unchanged.
