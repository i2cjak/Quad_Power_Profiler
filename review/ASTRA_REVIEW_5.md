# Fifth independent release review · Quad Power Profiler

**NO. Hold the assembled prototype run and the combined order.** In simulation the ESR rule leaves a 1 W resistor at 1.316 W while the protection task keeps feeding the watchdog. A permitted supply transient also drives both inputs of the fast reverse comparator outside its specified operating range. I found no intrinsically unmillable case feature. The shell can be machined independently once the plug envelope and assembly details below are settled.

| BLOCKING | HIGH | MEDIUM | LOW | Total |
|---:|---:|---:|---:|---:|
| 1 | 1 | 6 | 2 | 10 |

Reviewed commit `0b80a49a9b1e7fe2e96ece7b7d1f9d8c0ef664c1`, 22 December 2026. The board fabrication file specifies five boards with top assembly. The later order note distinguishes five fabricated from a minimum of two assembled. One case set is one shell and one base. U1101 remains customer supplied. I evaluated the stated firmware rules and their executable reference. No hardware was measured.

The branch advanced during review. I also checked the in-scope changes through `30d43fe13db065e71438495f3ea8823eed8d290f`, including the revised front/top DXFs and `mfg/ORDER.md`. The electrical, STEP and test files I evaluated were unchanged. Line references use `0b80a49a`. A new link in `DESIGN.md` moves subsequent lines down one at the later commit.

**Release decision.** T1 needs a defensible limit on unseen branch power and a regression test before release. T2 could require a change to four populated networks. Resolve that risk before freezing copper or qualify the actual detector with a fixture. T3–T8 identify specific prototype or assembly risks. The approved architecture and operating restrictions stand.

## Findings

PCB coordinates are millimetres in the board file, viewed from the top. Case coordinates use X = PCB x − 30, Y = 165 − PCB y, Z up from the board underside. Channel 1's 200-series circuitry repeats in the 300s, 400s and 500s. Bank 1's 600-series circuitry repeats in the 700s.

### T1 · BLOCKING · A load synchronous with CNV can defeat the branch energy limit

**Location.** `DESIGN.md` lines 181–189 and 193, `sim/fw_rules.py` lines 38–66 and 108–130, `sim/tb/tb20_firmware_rules.py` lines 19–25. U209.7 holds range 5. U601.11 through RN602.4–5 drives Q608.1. Current flows from VSNS1 through R607.2–1 and Q608.3–2 to VISO1. U205.1 feeds U803.3 through R801/C802. The second bank uses R707, Q708 and U807.3. The [fitted 25121WF620KT4E](https://pcbparts.dev/mcp/datasheet/C406924) is 6.2 Ω, 1 W.

**I reproduced the previous two 1 kHz cases successfully.** The new rule correctly squares individual frame currents. A second failure occurs when the ADC sees the same part of every load cycle. The thermal input is the mean of the continuous squared resistor voltage divided by resistance. A sample of the filtered current every 10 µs cannot bound that quantity for the loads currently allowed.

| My additional runs | Load high | Delay from CNV | R607 dissipates | Rule 12 sees | Minimum VOUT | Decision |
|---|---:|---:|---:|---:|---:|---|
| A | 0.88 A | 0 µs | **1.31621 W** | **0.81240 W** | 1.468 V | Still on after 20 s of replay |
| B | 0.66 A | 4.5 µs | 0.74032 W | 1.03441 W | 2.350 V | Off at 2.979 s, branch power |

**Reproduction.** Use `sim/bench.py:chan` as in tb20, initialized in 5 V source mode, OUT enabled, BCOMP = 0, LOCK = 12 V, only G7 high, ordinary running range clocks. Connect 10 µF from OUT through **2 Ω in series with the capacitor** to ground. This is a load parameter, separate from the emulated 6.2 Ω. Use the following additional load for A. For B change 2000u to 2004.5u and 0.88 to 0.66.

```spice
VCX cx 0 PULSE(0 1 2000u 0.1u 0.1u 5u 10u)
BPX out 0 I=V(cx)*0.88*0.5*(1+tanh((V(out)-0.2)*30))+V(out)*1e-6
VCNV cnv 0 PULSE(0 3.3 0 5n 5n 9.2u 10u)
```

Append the `ADC` fragment from `sim/tb/tb17_restart.py` line 27 with R801, C802 and XU803 including the acquisition switch. Run 10.01 ms. Integrate `(V(vs) − V(net__q608_d))² / 6.2` over 5–10 ms. I repeated A and B with maximum step 50 ns at relative tolerance 0.001 and 20 ns at 0.0003. A changed from 1.316218 to 1.316214 W and B from 0.740317 to 0.740315 W.

Pass `v(net__u803_in)` as `v(ina)` to `fw.ticks` with `t0=10e-6-5e-9`, 62.5 µV rounding, current `(x-VOFS)/GAIN/reff(r)*0.98049` from tb20's −1.951% gain correction and path resistance `reff(r)+RSW`. Call `fw.decide(fw.Source(5,(7,),False), rows, hold=20, loop=5)`. This repeats the last five settled **milliseconds of readings** digitally. Only the first 10.01 ms were simulated in SPICE.

All 500 settled readings passed the host mask in each case. In A, FLT_N stayed above 3.298 V, peak bank current was 0.562 A and the reconstructed regulator voltage was 4.454 V, above 3.75 V. The energy accumulator stayed at zero. The simulated resistor current was 461 mA RMS, versus 362 mA inferred from the samples. The 1 W continuous limit corresponds to 402 mA RMS. At the simulated power the 0.4 J excess budget above 0.9 W lasts about **0.96 s**. With a 0.5 µs shift to the preceding side of CNV I still got 1.316 W versus 0.798 W. A separate 1 µF, 10 mΩ test at 0.85 A and +8 µs gave 1.218 W versus 0.756 W. The load stays below 1 A and the task continues to run. A periodic DUT can overheat a branch in A or lose power in B. These are two consequences of the same sampling error. Actual temperature and time to damage remain unmeasured.

**Smallest correction.** Keep all twelve steps. For each setting bound unobserved power using the worst available path voltage, allowed peak current, calibrated branch split and tolerances. When measurements cannot establish a tighter safe bound, charge the corresponding worst-case energy to the existing budget or stop with an explicit overload/uncertainty indication. For example the 5 V, G7-only DC ceiling from 5/6.2167 alone already permits about 4 W in R607. A sampled 0.812 W cannot certify safety. To preserve normal pulsed operation, validate a measurement of the missing AC energy or a proven bandwidth and peak bound. Sweep **load versus CNV** phase, frequency and slow beats as well as the millisecond task phase. Require A to end within the budget and B to run when its safety is established. Changing only the tick phase, averaging more identical samples or relying on watchdog expiry cannot close A.

### T2 · HIGH · Both fast reverse inputs can exceed the guaranteed common-mode range together

**Location.** U214.2/.3, D214.1/.2, U214.8 and D214.3 at +5VA, REV_N at U214.1. See `sim/tb/tb21_reverse_detector.py` lines 19–22, `sim/models/wrappers.lib` lines 318–328 and `sim/REPORT.md` line 1533.

**Evidence.** The [AiP3206 electrical characteristics, VCM and absolute ratings](https://pcbparts.dev/mcp/datasheet/C52994643) give VCC + 0.2 V for common mode and VCC + 0.5 V for absolute input stress. I replayed `live(0.8,5,0.5e-6,10e-6)` with the fitted BAS40-05 model, 10 mA load, 50 mΩ lead resistance, 1 µs transition at 2 ms and +5VA = 5.000 V. Integrating the time when **both** pins were above 5.200 V in the following 100 µs gave 92.09 µs at 27 °C and 92.14 µs at 0 °C. The higher pin peaked at 5.342 and 5.378 V respectively. The separate tb21 cold high-forward-drop variant reached 5.418 V for that step.

The 5.5 V stress ceiling held. The wrapper compares the differential at any common mode as long as supply exceeds 2 V. The test can therefore pass while comparator behavior during ringing and recovery is unspecified. A wrong output can inhibit a forward path or delay the fast disconnect via U204.11 and the driver enables if current reverses. The other detector U208.14 shares REV_N. I did not demonstrate destruction or loss of both detectors.

**Smallest correction.** Add a simultaneous common-mode and recovery check to the live-step test. Qualify trip and release against the actual excursion with a superposed reversal, or attenuate both inputs including the C244/C245 fast paths symmetrically and retune the bias to keep common mode in range. Recheck the warm leakage corners and reverse delay. This concerns the existing detector during a supply step with leads connected.

### T3 · MEDIUM · The protection task can keep running when the host rejects every frame

**Location.** `review/RESOLUTION.md` line 30, `DESIGN.md` lines 189 and 194–199, `sim/fw_rules.py` lines 15–22, 40–52, 57–66 and 114–116. The inputs are U201.12–15 → U802, U803.3 and U813.11.

**Evidence.** `ticks` supplies `ok`. `Source.measure` separately tests range 5 and ADC bounds. I fed `Source(5,(11,),False)` 60 successive 1 ms rows at VMON = 0.75 V, 20 mA, x = 0.252 V, path 0.057 Ω and no fault. With EVT high and all tags 0000, then independently with EVT clear and alternating 1000/0000, `validity` accepted **0/100** each time. The blind timer remained zero and neither run stopped. With just 90 frames received, 45 range-5 and 45 range-4 alternating, the reference still accepted the row. Line 43 permits 45 instead of 50 usable frames. I injected synthetic data to test the guard. These are not claims about normal range behavior with LOCK asserted.

Rule 12 explicitly uses a narrower test than rule 14, contrary to the closure claim. An event-corrupted interior reading can reset the blind timer and enter the squared-current calculation. A short row also advances the voltage filters by fewer than 100 samples.

**Smallest correction.** Carry the common validity mask into the energy estimator, require 50 usable slots of the expected 100, preserve time for missing samples, and test flags and neighboring tags across tick boundaries through `Source.tick`. If event data are intentionally used for protection, prove a conservative bound for them and document the distinction. Test the 49/50-frame and 49/50-ms boundaries.

### T4 · MEDIUM · Clock and serial data cross changes in their nearest return plane

**Location.** R1105.2 ADC_SCK, R1119.2 CNV and U810.7 → U802.10 SDO4 on B.Cu. I intersected routed centerlines with the stored In2.Cu fills, including antipads.

| Net | B.Cu length | Outside In2 GND | Directly over VSYS | Longest continuous interval outside In2 GND, PCB bounding box |
|---|---:|---:|---:|---|
| ADC_SCK | 145.66 | 91.42 | 17.05 | 39.71 mm at x 200.30–237.75, y 47.60–50.80 |
| CNV | 88.12 | 65.75 | 32.17 | 21.19 mm at x 205.30–226.49, y 50.30 |
| SDO4 | 110.08 | 83.72 | 6.88 | 41.42 mm at x 145.31–186.69, y 46.90–47.00 |

In1.Cu remains continuous farther away. SCK and CNV each use 15 vias. At one SCK transition the closest ground via is 4.95 mm away. The nearby reference changes between ground, other copper and a more distant plane. Extra loop inductance, coupling and threshold recrossing matter with nine loads and a modeled 1 ns register hold margin before skew. Length alone does not establish timing failure.

**Smallest correction.** Prioritize the long SCK span and CNV crossing for routing against continuous ground, with nearby return vias at layer changes. Check the loaded edge at the first and last receivers and both sides of U813 → U909 before accepting the existing paths.

### T5 · MEDIUM · Nine vias in the MCU exposed pad can draw solder away from the joint

**Location.** U1101.53, x = 215.415, 216.600, 217.785 crossed with y = 39.415, 40.600, 41.785. See the PTH T1 drill, F.Mask, F.Paste aperture D68 and board fabrication notes.

**Evidence.** Nine 0.30 mm drilled vias open into one 4.70 mm square ground land. The reverse mask covers the vias. The 16 rounded paste windows are 0.95 mm square with R0.2375 corners, giving about 13.67 mm² or **61.9%** coverage. Their nominal edges clear the nearest drill by about 0.104 mm. There is no direct nominal paste flash into a hole. Molten solder can still wet the common exposed land and enter the barrels. Neither the fabrication file nor the assembly notes specify fill or an accepted process for this footprint. Variable standoff or voiding here affects the MCU ground joint.

**Smallest correction.** Obtain explicit process acceptance for this staggered stencil and via pattern, with first-article X-ray, or specify filled and capped vias for these nine locations. Preserve the grounding.

### T6 · MEDIUM · Front standoffs can make unintended chassis contacts

**Location.** H1–H4 at PCB y 148, x 83.52, 140.72, 197.92 and 255.12. See `mech/ENCLOSURE.md` lines 31, 53 and 67, and the shell masking note.

**Evidence.** The 3.2 mm holes are unplated. Ground copper starts at radius 1.85 mm **on both faces**. A 5.5 mm across-flats metal standoff bears out to at least radius 2.75 mm. At H4 the ground via at (257.90,147.90) has its land edge at radius 2.532 mm. Tightening the stud to 0.5 N·m rubs the mask over ground. The stud screws into a bare tapped thread. The first VOUT surface fill starts at radius 3.60 mm against a 3.50 mm front boss, leaving 0.10 mm nominal projection margin. In2 also has buried +12VA at radius 1.85 mm. The cited 4.3 mm distance applies to tracks, excluding pours and via lands.

The mask and front anodize are doing the insulating. An abraded mask can create a front ground bond and a parallel return via the case. I saw no bare live pad contacting the case at nominal alignment. The buried rail cannot contact the boss through intact laminate.

**Smallest correction.** Clear surface copper and via lands from the front bearing footprints including placement tolerance, or provide positive insulation on the rotating bearing faces and account for its thickness. Keep the three intentional rear contacts. Test front isolation before installing the rear bonds.

### T7 · MEDIUM · The thermal pad instructions point to the wrong devices

**Location.** `mech/ENCLOSURE.md` lines 32, 47, 51 and 65, `mech/enclosure_hardware.step` and `mech/enclosure_shell.step`. The four small pads repeat at 57.2 mm pitch.

**Evidence.** The first 6.5 × 7.7 mm pad occupies X 6.40–12.90, Y 89.85–97.55, Z 2.40–3.50. The landing covers **Q201/Q202** at (10.7,95.6) and (10.7,91.6). The converter U203 at (21.3,106) and L201 at (13.4,106) are entirely outside it. Following the instruction to stick pads on the converters misses the lands. The nominal STEP solids show about 0.20 mm air between the modeled FET tops and the already compressed pads. The 26 hardware contacts in the fit result are in the two bank regions, including Q601/Q701. They do not demonstrate compression at the eight pass devices.

A 1.50 mm sheet across the modeled 3.50 − 2.20 = 1.30 mm gap would compress about 13%, versus 27% across a 1.10 mm gap. Real package height, solder and flatness determine the actual result. Incorrect placement loses the intended heat path.

**Smallest correction.** Issue a six-pad placement detail identifying Q201/Q202 through Q501/Q502, small pad centers (9.65 + 57.2k, 93.70), k = 0…3, and 54 × 8 strips centered at (32.70,47.60) and (89.90,47.60). Use actual installed heights for compression. Check impressions on both FETs and all bank resistors.

### T8 · MEDIUM · The stated USB plug envelope does not clear the rear corner radii

**Location.** `mech/ENCLOSURE.md` lines 24, 27 and 74. Rear openings of `enclosure_shell.step`, X 119 and 172, Z 3.23, Y 136.2–139.2, J1201 and J1101.

**Evidence.** Each 13.2 × 7.5 opening has R2.60 internal corners. I intersected a centered 12.35 × 6.50 rectangular overmold gauge, Y 136 to 140, with the STEP shell. The intersection was **2.088 mm³ per opening**. At a sharp corner the distance to the radius center is √(2.175² + 2.10²) = 3.023 mm, exceeding 2.60 mm by 0.423 mm. The modeled receptacle mouth is about 4.55 mm behind the outside face. A plug shoulder must enter the recess to seat fully. A sufficiently rounded overmold fits. This test addresses the envelope in the notes and makes no claim that a particular standards-compliant cable fails.

**Smallest correction.** Specify and gauge the actual two intended plug profiles, including corner radii and insertion depth, or relieve the opening corners for the full stated box plus tolerances. The machining note about a 6 mm cutter also needs a window exception. Use a cutter of diameter at most 3.2 mm for the R1.6 header corners and at most 5.2 mm for the USB corners, allowing finishing stock.

### T9 · LOW · The shared-clock calibration pause still has an inconsistent entry condition

**Location.** `DESIGN.md` lines 202–206, U209.11, U201/U301/U401/U501.11 and common DNSTB.

**Evidence and effect.** Rule 16.1 asks the fixture to hold the forcing current until the clocks stop on ranges 2–5. Line 206 forbids any load with clocks stopped and invalidates every sample until 50 µs after restart. The output state is now explicit. Literal implementation still either loses the forced tag before stopping or discards the intended zero. This matters at eight held terminal zeros per channel.

**Smallest correction.** Explicitly allow the selected current fixture only through the freeze/removal transition. Keep the other channels unloaded and out of ammeter mode. After settling, take tag-checked calibration data during the pause and invalidate ordinary streaming data through the 50 µs restart interval.

### T10 · LOW · Two reported worst cases exclude more severe passing rows

**Location.** `DESIGN.md` line 126, `review/RESOLUTION.md` lines 23 and 28, `sim/REPORT.md` lines 843, 847, 1490, 1537 and 1626.

**Evidence and effect.** tb12 `p15_slow` (15 V, 0 °C, 100–300 ms fall) gives **103 mV** REF above VDD. The 79–80 mV statement covers the abrupt unplug subset. The row labelled for 5/4.75 V ports also contains this 15 V case. The 3.3 V, 1 mA, 3 A × 3 µs reverse/retry case in closed-loop tb20 reaches **3.925 A** at the supply terminal. tb21 reports 3.642 A for its own restart. Using 3.64 A as the overall upper bound understates the test stress. Neither larger value fails the corresponding 300 mV absolute or 10 A bench limit.

**Smallest correction.** Separate abrupt and slow removal rows, and name the retry stimulus and bench when quoting each peak. Use 103 mV and at least 3.925 A for the combined test envelope.

## Closure of the fourth review

I treated each S finding as the specific reported failure plus its requested check. A closed replay is not a general guarantee for other inputs.

| ID | Status | What I found |
|---|---|---|
| S1 | Closed | D802.1/.2 take +12VA/+5VA, common cathode .3 feeds VCL_SUP at U814.8, R828.1 and C836.1, 22 µF. In the 0 °C host-present unplug at 60 ms, normal and dropout models gave 76.40/76.31 mV maximum REF−VDD. With ×0.8/×1.1 capacitors and 25 mA load term I got 77.60 mV overall, **6.67 mV after removal**, versus 317.8 mV previously. At 4.75 V with 7 mA rail load active down to 2 V I got 76.40 mV overall and 1.34 mV after removal. T10 covers a separate slow fall. |
| S2 | Not closed | R297/R298 are now both 10 kΩ, R294/R296 1 kΩ, C244/C245 1 nF, R295 1.2 MΩ and D214 BAS40-05. At 3.3 V, 200 nA, 1 µF, 5 ms the resting differential stayed +72.1 mV at 27 and 45 °C and with 2 µA per junction added at 27 °C. AMM_G stayed at 11.84 V. The isolated 5 V, 150 mV/µs replay tripped at 64.09/63.69 mV. The false rest trip is gone. T2 remains on common-mode recovery. |
| S3 | Closed | C240 = 220 pF and R290 = 330 kΩ. I got the old **40/40** misses at 75 ns with 346.5 pF/217.8 kΩ and the loaded REV_N model, minimum 0.62145 V. With 231 pF/326.7 kΩ, 3.33 V, 3.5 µA, 56.3 Ω/35 mA and 0.61/1.22 V thresholds I got 0/40, 0.49975 V and 13.18 µs high. Both 104 ns trials caught all 40. tb19 gave 0/1,680 missed, 0/480 missed pairs and 11.51 µs minimum. Eight weak-sink tb17 source reversal phases with 30 pF EVT load gave 1.705% maximum retained error using the five-following-frame exclusion. |
| S4 | Not closed | The original square-of-mean bug is corrected. At 0.74 A, 470 µs, phase 0, R607 averaged 1.38624 W, minimum VOUT 0.356 V. The calibrated estimate was 1.40885 W and the replay stopped at 789 ms. T1 defeats the same overload protection with good frames at another permitted frequency. |
| S5 | Closed | Rule 9 now filters the drop with the 100/75 µs poles of R249/C228 and R258∥R259/C234 at U1101.10. At 0.60 A, 330 µs, phase 380 µs I obtained 0.59943 W actual, 0.60919 W estimated and 1.246 V minimum VOUT. No collapse in 60 ms or four seconds of periodic replay. T1-B stops on branch power, a different decision. |
| S6 | Closed | Rules 7 and 8a and `Ammeter` now separate prepare, ramp, close, qualification, running and restart. The DAC steps at 0.1 ms, 1% per step. The precharged terminal requires confirmation. Closed-loop tb20 reached run after one and two retries, latched on loss during retry, and disarmed on command. Returning after opening drew at most 0.7743 mA in the return cases. See T10 for the other peak. |
| S7 | Closed | R1217 = 11 kΩ at U1208.5. Rule 2 and the power limits state the charger/cable condition. At 14.25 V, 0.25 Ω and modeled 2.5 V dropout, tb12 gave 11.06 V and 24.52 mV early-trip margin. This bounds the modeled corner. The [L78M12C table](https://www.st.com/resource/en/datasheet/l78m.pdf#page=12) starts regulation specifications at 14.5 V input. Qualify the real dropout. |
| S8 | Not closed | Raw pattern decoding, ADC endpoints, adjacent tags and flag window are present in `validity`. T3 demonstrates the reference guard bypasses part of that mask. |
| S9 | Closed | Rule 16 now keeps OUT_EN high for all terminal zeros, runs gain with clocks on and uses CAL with OUT_EN low only for isolated range 1. Rule 17 uses Zfactory + ISO_now − ISO_factory. tb14 matches this arithmetic. T9 concerns pause entry and which data to retain. |
| S10 | Not closed | 1,058 fitted parts plus seven holes, 1.24 A, 2.922%, updated flag window and PG_BUF plus 1 µs in tb12 line 155 correct the older items. T10 still affects the present limits summary. |

For S4 and S5 I used the previous 5 V G7-only load with 10 µF/10 mΩ, 1 MΩ parallel, start 2005 µs, 1 µs rise/fall, 1 ms period, 60 ms duration, 1 µs maximum step and relative tolerance 0.001. I integrated R607 over 5–59 ms, then ran the protection reference with the prior tick offsets. With nominal gain I got 1.46548/0.63368 W and cutoff at 710 ms/none. Repeating the final 40 rows supplied the longer digital replay. The additional T1 test explicitly includes the sample switch.

## Hard requirements

“Met” denotes a checkable design or file property at this snapshot. “Needs hardware” means the design and available evidence support a prototype test but cannot establish the stated performance. “Not met” identifies a specific counterexample. I have treated back-power as energizing the host supply, with off-state device leakage reported separately.

| Requirement | Status | Evidence and remaining limit |
|---|---|---|
| Four channels | Met | Four replicated analog paths and four separate converters. |
| 0.8–5.0 V source | Needs hardware | DAC and regulator path present on each. Archived tb05 covers settings. Confirm terminal endpoints with the selected burden compensation and actual wiring under load. |
| 0.8–5.0 V high-side inline ammeter | Needs hardware | Separate Q203/Q204 input pair and Q213/Q214 output pair with high-side shunts. Archived tb06 gives 64.9–70.62 mV at 1 A before copper. See also rerun startup and reverse tests. T2 limits transient assurance. |
| 200 nA to 1 A continuous and ≥1.2 A peak | Needs hardware | tb14 predicted 2.922% calibrated 99th-percentile error at 200 nA and limit range 1.240–1.375 A. Validate leakage, four-channel temperature, hot safe operating area and pulse width. |
| Five ranges | Met | R250–R254 = 1 kΩ, 82 Ω, 6.8 Ω, 0.56 Ω, 0.05 Ω, with parallel paths and four range bits. |
| Simultaneous ≥100 ksps | Needs hardware | One CNV every 10 µs to four TPC5161s. 104 bits fit at 12.8 MHz. Verify timing on the routed board, sustained capture and no lost frames. T4. |
| Reverse current in all states without damage or disturbance of others | Needs hardware | Off, unpowered, sourcing and inline cases exercised in tb08. T2 leaves a specific unqualified interval. Hot-device stress and neighbor response still need measurement. |
| ESR emulation on channels 1 and 2 | **Not met** | Both twelve-step banks and bypasses are fitted. T1 leaves a 1 W branch continuously overloaded in allowed operation. |
| 4 mm and 2.54 mm access to VIN, GND, VOUT per channel | Met | Twelve sockets at 13.5 mm pitch and four right-angle 2 × 6 headers. Case mapping below. |
| Four logic inputs per channel, 0.8–5 V | Met | Sixteen protected inputs, threshold follows half the channel voltage. Archived tb13 gives 49.84% at 0.8 V and 50.06% at 5 V. Verify edge behavior and thresholds on hardware. |
| Separate USB-C PD power and USB-C High-Speed data | Needs hardware | J1201/U1202 have 15 V, 3 A straps. J1101/U1102/U1101 have the separate data path. Confirm negotiation, both cable orientations and High-Speed enumeration. |
| Host never back-powered | Needs hardware | D1204 cathode to U1206 input, anode to USB_VBUS, R1125 = 10 kΩ to ground. Hot-leakage tb12 gave 50.09 µA into the off-host fixture and 0.5003 V open. No sustained 5 V source path found. This is finite leakage. Measure with the actual MCU, protector and host. |
| Electronics below $80/device | Met | $73.3034 for one including $5.94 for U1101 at the stated snapshot. $66.3601 each at five. Acquisition price is conditional on customer supply. |
| Zero global labels | Met | Zero global-label records in the project schematic sheets. |
| No commercial profiler names | Met | None found in reviewed design text, labels, legends or release package. |
| 6061-T6 milled enclosure, no impossible features | Met | Two valid solids, accessible machining directions, blind tapped bosses and reachable windows with suitable tools. T7 and T8 affect use and shop instructions. |

## What I verified myself

### Scope, electrical files and tests

- I worked from a commit archive under `/tmp`, omitting the three concurrent work areas specified in the request. I used the supplied KiCad 10.99.0-bp.17.4 CLI on copies, without refilling. No live editor, project build in place, ordering or upload was used.
- I reran all-severity ERC and DRC with schematic parity, read the project rules and compared the exported XML with the board and the project's reviewed netlist using `plan/check_all.py`. Zero reported ERC violations, DRC violations, unconnected items or parity differences. The project's ignored checks remain in effect, including missing courtyards, footprint filters, component type versus pad type and SPICE model issues. I therefore checked those interfaces independently where material.
- The reviewed netlist comparison covers 701 connected nets and 3,292 pins. My XML-to-board pass matched all 3,359 named pin/net pairs including singletons after normalizing escaped slash characters. Channel replication gives four sets of 189 parts and 134 local nets, two banks of 34 parts and 48 local nets, with the direct join on channels 3 and 4. The 1,065 XML references include seven mechanical holes.
- I counted 1,689 passing entries in the 30 archived result tables. I reran **527** checks with ngspice and the Python benches on the primary channel/shared sheets. tb08 135, tb10 41, tb12 75, tb14 40, tb19 6, tb20 136, tb21 94. Every rerun row matched its archived row. The S replays, synthetic guard tests, individual tb16 stress tests, additional tb17 cases and T1 stimuli are separate. I did not rerun the remaining 1,162 entries.
- For tb08 I obtained 0.779 nA past the output switch at 5 V with the channel off and 5.083 nA in the four-driven, unpowered test. +12VA rose 30.05 mV. With the 0.8 V non-sinking source, 100 µF and 5 V applied, the model reported 0.4403 mA steady reverse current and 0.82 V on the source capacitor. The stiff 10 mΩ case gave 3.327 mA. These results concern specific paths and test conditions.
- In tb12 I obtained 2.128 A nominal full-load input, 2.299 A on the weak supply, and 5.31 A peak during the fastest modeled PD voltage ramp with 81.5 µF. I traced D1203 and D1204 to U1206 separately from U1205 and U1207. The off-host subtest at `sim/tb/tb12_power.py` lines 76–90 is a reduced diode/rail model. It cannot certify leakage or pin behavior of an actual connected USB PHY.

### Board review against section 6 of the fourth review

**1. Force and sense.** I followed U203.2 → L201 → VBUCK → Q201/Q202, and J1001 → Q203/Q204 to VREG, then the five parallel paths to VSNS1, Q601 or the selected branches to VISO1 and Q213/Q214 to VOUT1. R201.1 (54.975,90.900) is on the VREG common copper. R202.1 (50.800,90.825) takes a separate route by (51.9,90.9) to the VSNS via at (46.7,100.6), close to R254.2 centered at (46.7,102.8625). R296.1 (74.925,98.9) returns by (72.2,99.7) to (48,101.7). R294.1 (74.925,100.6) takes a VREG branch shared locally with the light R298 bias. The pairs span the parallel network, including the switches. R241.1 is on the regulator side and R249.1 on the terminal side. There is no independent remote DUT ground contact.

I built a separate resistive sheet approximation from stored polygons, segments, vias and lands at 19.96 nΩ·m, 35/15.2 µm outer/inner and 1.6 mΩ per via barrel, with near-equipotential pads. I used 0.065–0.10 mm grids for force nets and a coarser 0.25 mm return grid. The shunt split tested was 1.13/0.11/0.01 A. Results depend on terminal placement, pad models and mesh. They check magnitude and bottlenecks.

| Path | My drop in mV | `review/PCB_CHECKS.md` in mV |
|---|---:|---:|
| L201.2 → Q201.5, 1.25 A | 1.23 | 2.4 |
| Q202.5 → Q209.1, VREG | 5.25 | 5.8 |
| R254.2 → Q601.5, VSNS | 1.46 | 2.8 |
| Q601.1 → Q213.5, VISO | 4.21 | 4.5 |
| Q214.5 → J1002, separately to J1004.1/.3 | 1.63 / 8.71 | 2.3 / 8.8 |
| J1001 → Q203.5 | 5.12 | 5.6 |
| J1201 power contacts → Q1201.2 at 2.47 A | about 7.1 | 9.1 |
| Q1201.3 → farthest buck at 2.47 A | 24.2–24.4 | 25.8 |

R201.1 and R294.1 differed by 0.58 mV in the high-current solve. R202.1 and R296.1 agreed within 1 µV there. The extra sensed high-range copper was about 0.25 mΩ in this approximation. In a four-channel source return calculation with 1.25 A injected at each ground socket, 0.75 A removed at each local buck ground, shared regulator contributions of 0.35/0.12 A and 2.47 A returned at J1201, U803/U807/U809/U810 pin 4 spanned **0.75 mV**. Socket to corresponding converter differences were 1.28–2.21 mV. This calculation omitted the case, cables and joint resistance. I would not use 0.7 mV as a guaranteed upper bound or refer the whole ground difference directly to a differential shunt input.

**2. Precision nodes.** R201.2 and R202.2 traces are 2.40 and 2.20 mm on F.Cu. Same-face neighbors include feedback, VREG and REV_N, and GS4 at R202.2. Approximate nearest edge distances using pad envelopes were 0.21–0.23 mm to REV_N and 0.18 mm to GS4. No VIN, +12VA, buck switch node or clock within 1 mm of the two inputs. U210.10 is 2.40 mm from R249.2 and 2.28 mm from C228.1. VOUT_B, SGND and VTRK are nearby. The switch pin U203.2 is 28.54 mm from U202 center. The 200 nA signal on 1 kΩ is 200 µV. Only 40 µV fits a 20% budget. Leakage, offset gradients and coupling from REV_N and gates require the cleaned assembly.

**3. Switching and control loops.** C201 is 2.23 mm from both U203 supply/return pins. U203.2 to L201.1 is 4.51 mm, U203.6 to C207.1 is 1.95 mm. U203.4 goes to R212/R216/R217/C209, with the C221/C226 loop near U210 away from SW. U206/U207 pin 6 to C215/C216 is 2.40/2.43 mm. I traced separate gate feeds, ground returns, C229 at VSNS and C246 on the VOUT side. U204.13 to C240, D211 and R290 is 2.46, 3.81 and 4.14 mm. EVT_RC is 3.66 mm on top. Total branched REV_N and PANIC_N copper is considerably longer, 68.43/44.21 mm with six vias apiece. MR_N is 14.32 mm. tb19 includes the driver loads. Routed coupling and all trace parasitics are outside its guarantee.

**4. Current and heat.** I counted 837 ground vias, 26 VSYS and, for channel 1, 14 VBUCK, 21 VREG, 17 VIN, six VSNS, 34 VISO and two VOUT. The high-current paths use pours in addition to narrow sense tracks. The VSYS solve put 0.57–0.58 A in the busiest via and about 0.54 A on the incoming supply's busiest via. Local sampled peaks on the 0.075 mm mesh reached 4.43 A/mm at (141.26,35.91) near Q1201 and 1.58 A/mm on In2. The input neck on top near (142.99,39.25) gave 3.20 A/mm. These local current-crowding estimates depend strongly on the via and terminal model. I could not reproduce 2.3 A/mm as a strict pointwise maximum. The voltage drops are consistent with a viable prototype path.

The pass and isolation FETs use copper pours on their respective drain nets. Within 5 mm of the drain centers I counted eight same-net vias at Q201 and ten at Q203, none at Q202, Q213 or Q214. The latter rely on lateral copper to reach other areas. U1204 has 12 ground vias within 5 mm of its tab center. U202 center distances to R222/R254/Q202 are 12.9/15.7/20.2 mm. U801 to U1205 is 17.1 mm. Y1101 and U1101 to U503 are 12.3 and 19.5 mm. These are center distances. With the reported 0.78 W concentrated in a single device, multiplying by the [AON7544 sheet's](https://pcbparts.dev/mcp/datasheet/C315567) 75 K/W maximum steady junction-to-ambient value gives a 58.5 K rise on its test board. The copper and case here differ. This is a scale estimate.

**Individual pass-device stress.** I replayed selected tb16 overloads in the scratch copy with zero-volt current probes in each drain. I integrated signed VDS × ID separately for each FET, measuring its drain relative to the common source from the 2 ms fault edge to the end of the run. The original bench multiplies total drop by the downstream shunt current. Charging currents make this slightly different from the sum at the drains.

| Stimulus | Original pair calculation in my run | Energy from drain probes | Largest instantaneous positive product |
|---|---:|---|---|
| 0.8 V source into 0.35 Ω for 60 ms | 42.442 mJ | Q201 38.24 mJ, Q202 4.38 mJ | Q201 3.03 W at 1.23 V, 2.46 A |
| 5 V inline into 50 mΩ for 14 ms | 26.311 mJ | Q203 24.20 mJ, Q204 1.20 mJ | Q203 36.23 W at 3.86 V, 9.39 A |
| 3.3 V source into 50 mΩ for 60 ms with retries | 7.312 mJ | Q201 5.79 mJ, Q202 1.71 mJ | Q201 25.52 W at 0.91 V, 27.94 A |
| 5 V source into 50 mΩ for 50 ms with retries | 4.520 mJ | Q201 3.76 mJ, Q202 0.95 mJ | Q201 40.97 W at 1.01 V, 40.49 A |

In the 0.8 V trial Q201 took about 90% of the first pair's energy. Its 3.03 W peak is under the 9 W DC thermal rating with the case held at 100 °C. In the two source shorts Q201 spent 0.28 and 0.54 µs cumulatively above 23 W. The maximum absolute drain current was 45.8 A in the 5 V source short. That is below the 120 A pulsed package rating. The 45 A bench check applies to the shunt path, which measures a different current. The source shorts needed the bench's 700 ns maximum step retry for convergence. Q203 reached 29.94 A at only 0.140 V. Its power exceeded 23 W for a cumulative 578 µs. That is a pulse train, so treating it as one 578 µs pulse at a fixed 25 °C case cannot certify it. Figures 9–11 are a single-pulse and thermal-impedance reference. The 26 mJ avalanche number describes a different event. Verify actual VDS, ID, pulse widths, cooling between retries and case temperature on Q201 and Q203 first, then their partners. I found no demonstrated SOA violation from the computed peak products alone.

**5. Simultaneous sampling.** In1 has no tracks and one connected ground fill of about 29,837 mm² with local clearances. In2 has 698 tracks and about 4,834 mm² of ground across 609 stored fill pieces. T4 quantifies the return changes. U803/U807/U809/U810 have both .4 and .5 grounded. Local reference capacitor distances from .1 are 2.57/2.60/2.04/2.03 mm. The input capacitors are 2.13–2.19 mm from .3 and 100 Ω resistors 2.62–2.83 mm. R802 feeds VREF_ADC, 202.21 mm of branched 0.15 mm copper with 12 vias. D801 is near the first reservoir. R829 and Q801 are 3.63 mm apart by center. The reservoirs supply fast charge locally. Check inter-channel conversion kick and reference dump current on the shared ground.

I traced **U803 → U807 → U809 → U810 → U802 → U804 → U813 → U909 → U910 → R965 → U1104 → U1101.4**. Converter pins 7/9 and register pins 9/10 carry serial output/input respectively. U803.9 starts at GND. Received order is 16 inverted logic bits (channels 4→1, D3→0), four FLT_N then four EVT (4→1), 16 ranges (4→1, R5_N→R2_N), then ADCs 4→1 MSB first. The sum is 104. The clock starts at U1101.1 via U1103.6→14 and R1105. R1105/R1119/R1120 are 2.12/2.08/2.07 mm from their drivers, R965 is 1.71 mm from U910.9.

From the series resistors, my planar routed path lengths excluding via barrels were as follows.

| Pin group in chain order | SCK mm | CNV mm |
|---|---|---|
| U803, U807, U809, U810 | 143.12, 105.77, 37.22, 40.45 | 140.37, 102.25, 32.71, 38.21 |
| U802, U804, U813, U909, U910 | 74.43, 10.34, 21.55, 64.11, 35.92 | 69.51, 3.00, 16.94, 57.95, 34.74 |

At roughly 6 ps/mm, the CNV difference is 0.65 ns before barrels. The largest later receiver clock among adjacent registers is U813 → U909, 42.56 mm or about 0.26 ns. This agrees in scale with the published 0.8/0.30 ns. At 12.8 MHz, 1 µs + 104 clocks = 9.125 µs. The 9.2 µs CNV used with tb17 covers this. tb10 gave 147 ns conversion guard, 10.06 ns last-ADC-to-register setup, 1 ns register hold before skew and 13.58 ns MCU setup. The arithmetic leaves room for a prototype at 1.3 MB/s. It excludes reflected edges, pad loading variations and MCU scheduling.

**6. MCU and ports.** Y1101.1/.3 are 4.78/3.27 mm from U1101.37/.38. The closest DECD and DECRF capacitors are 4.41/3.19 mm away. DCC to L1101 is 4.03 mm. ANT .34 has no routed trace. DECUSB, VBUS_F, VDD and ground fanout are present. The QFN pad needs T5 process disposition.

The main USB data paths use the top over In1, approximately 17.0 and 19.2 mm, mostly 0.25 mm wide with 0.15 mm spacing. Including duplicate contacts and branches gives 19.09/23.50 mm. D− alone uses a 3.16 mm back-side duplicate connection with two vias. U1102.1 is 2.47 mm from J1101.A6. The main-path length difference corresponds to about 13 ps. I made a separate 2D electrostatic odd-mode estimate on a 5 µm grid with 0.21 mm dielectric, εr 4.4, rectangular 35 µm copper and ground below. It gave about 94 Ω differential bare and 87 Ω with an idealized εr 3.5 coating filling the gap to 10 µm above copper. The reported 91 Ω is plausible. These are uniform cross sections with no connectors, vias or etch variation. The job metadata indicates impedance control, while the actual fabrication options specify the standard build without an impedance order option. Confirm the stack used.

J1201's VBUS and CC/data contacts go to the power entry, clamp, switch and PD controller. The J1101 data nets are separate. D201/D206 protect VIN/VOUT. U901 and the other three arrays protect the logic ports. Jack access, marking and labels are covered below.

**7. Access.** I counted 44 top test pads, eight per channel and twelve shared. TP201–208 carry VREG, VSNS, AMM_G, OUTG, REV_N, EVT, FLT_N and INA respectively. TP1201–1212 cover VSYS, +12VA, +6V, +5VA, +3V3A, +3V3, PG_N, CTL_OE, VREF_ADC, VREF and two grounds. VIN/VOUT and local ground are available on the connectors. Locate TP205/207/208 by the assembly drawing and probe event lines with low capacitance.

### Land patterns, polarity and placement

I compared the fitted package families, pad numbers, local pin-one vectors, schematic functions and placed angles from the board and CSV. The following references are the principal drawing checks. Angles use the supplied top-side KiCad convention. A reel's zero-angle convention is a separate setup at assembly.

| Type and drawing | Checks against this design |
|---|---|
| U1101 [QFN52 pin map](https://docs.nordicsemi.com/r/bundle/ps_nrf54lm20a/page/chapters/pin.html-qfn52) and [package](https://docs.nordicsemi.com/r/bundle/ps_nrf54lm20a/page/chapters/mec_spec.html-qfn52_package) | 6 × 6 mm, 0.4 pitch, 13 per edge, 4.7 square EP53 ground. At 270° pin 1 is at (219.000,37.6375). VDD 6/42/51, ground 35/45/53, DCC 43, DECD 44, DECA 46, DECRF 36, ANT 34, crystal 37/38. Pins 17–21 are VBUS, DECUSB, D+, D− and TXRTUNE. |
| [AON7544](https://pcbparts.dev/mcp/datasheet/C315567), Q201 group | 3 × 3 DFN, 0.65 pitch, source 1–3, gate 4. Drain contacts 5–8 and heat paddle are represented by repeated land 5. Main drain land 1.98 × 2.45 plus extensions, four 0.95 × 0.72 paste windows. Q201 90°, Q202 270°. Checked the shared source in each back-to-back pair. |
| [HUSB238_002DD](https://pcbparts.dev/mcp/datasheet/C7471904), U1202 | 3 × 3 DFN, 0.5 pitch, 270°, pin 1 at (149.4,40.325). VIN 1, D+/− 2/3, CC1/2 4/5, SDA/SCL 6/7, R1208 14 kΩ on 8 and R1206 22.6 kΩ on 9 select 15 V/3 A, gate 10, EP11 ground. EP 1.8 × 2.5, four 1.01 × 0.73 panes. |
| [TPC5161-VS2R](https://static.3peak.com/res/doc/ds/Datasheet_TPC5161.pdf), U803/807/809/810 | MSOP-10, 0.5 pitch, rotations 0/180/0/270°. Pins 1–10 REF, VDD, IN+, IN− at ground, GND, CNV, SDO, SCK, SDI, VIO. Mode 0, SCK low on CNV rise and CNV held high agree with daisy-chain operation without busy indication. |
| [USBLC6-2SC6](https://pcbparts.dev/mcp/datasheet/C2687116), [USB-C](https://pcbparts.dev/mcp/datasheet/C165948) | U1102 270°, 1/6 D+, 3/4 D−, 2 GND and 5 data VBUS. Both receptacles 180°, paired A6/B6 and A7/B7, separate A5/B5, shared power contacts, grounded shields, locating holes and four shell slots each. |
| [Right-angle header](https://pcbparts.dev/mcp/datasheet/C41417354), [4 mm socket family](https://xonstorage.z8.web.core.windows.net/pdf/amass_242432_apr22_xonlink.pdf#page=1) | 270° throughout. Header has 12 holes at 2.54, pin square 0.64, diagonal 0.905, nominal drill 1.00 versus recommended 1.02. Jack pads Ø3, holes Ø2 at 15.7 centers for the two same-net terminals, 1.2 dimension on the drawing. J1102 SWD is a separate top 1.27 mm header at 180°, pin 1 +3V3. |
| [BAT54C](https://assets.nexperia.com/documents/data-sheet/BAT54C.pdf), D802 and other diodes | D802 0°, .1/.2 anodes and .3 common cathode. D213 and D1103 share that pin convention. D214 BAS40-05 has common cathode, D211/D212 BAT54A common anode. SMF, SOD-123, SOD-323 cathode at pad 1, including D1204. [Green](https://pcbparts.dev/mcp/datasheet/C2297), [yellow](https://pcbparts.dev/mcp/datasheet/C2296) and [red](https://pcbparts.dev/mcp/datasheet/C2295) LED cathodes go to pad 1 ground. D202/D203 90°, D1205/D1102 0°, D1101 180°. |
| SOT-23, -5 and -6 devices | BSS138, AO3404A and AO3401A map G/S/D to 1/2/3. REF3040 uses IN/OUT/GND. U1104/1105 use NC/A/GND/Y/VCC. U1205 and U1206/7 use IN/GND/EN/BP or NC/OUT. TPS54202 uses GND/SW/VIN/FB/EN/BOOT. SRV05-4 has I/O 1,3,4,6 and ground 2, with 5 open here. |
| [4D03 arrays](https://pcbparts.dev/mcp/datasheet/C33874), [L78M12](https://www.st.com/resource/en/datasheet/l78m.pdf) and other marked packages | Sixteen convex arrays, 0.8 pitch, four isolated pairs 1–8, 2–7, 3–6, 4–5. U1204 at 0°, input 1, tab/2 ground, output 3, 6.4 × 5.8 tab with four paste panes. Also checked SOIC, TSSOP, MSOP pin order and supply corners across the op amp, comparator, DAC, level shifter, logic and control families, Y1101 active 1/3 with grounded 2/4, and SW1101 orientation at USER. |

I also grouped the 311 placements checked for orientation or pin order by their CSV angles. Counts below include both instances of the USB connector and the through-hole parts.

| Reference group | 0° | 90° | 180° | 270° |
|---|---:|---:|---:|---:|
| Diodes and LEDs | 12 | 26 | 22 | 8 |
| Connectors | 0 | 0 | 3 | 16 |
| Transistors | 24 | 36 | 15 | 38 |
| Resistor arrays | 4 | 4 | 4 | 4 |
| Switch | 0 | 0 | 1 | 0 |
| ICs | 28 | 12 | 14 | 39 |
| Crystal | 1 | 0 | 0 | 0 |

No pin-one reversal or swapped signal pair emerged from these checks. The connector origins merit explicit assembly handling. For J1004, `positions.csv` line 333 is the pad-1 origin (89.87,−155.02), offset **6.35,1.27 mm** from drill-field center (83.52,−156.29). The other three repeat. Use the hole pattern and assembly drawing for these through-hole placements. The coordinates are consistent with the KiCad export.

### Manufacturing package

- I read `boards/quad_power_profiler/plan/make_fab.sh` and checked `mfg/quad_power_profiler/` independently. **22/22** SHA256SUMS entries verified. The checksum file is the 23rd file. A fresh plot on the copy using the same CLI and solder-mask subtraction matched all ten supplied layers, both separate Excellon outputs and the job data after removing generation timestamps. I also checked placement against a fresh export. I did not run the package builder in place.
- Independently parsing the front copper Gerber's persistent X2 pad and net attributes recovered **3,403/3,403** distinct named board pad/net combinations including test pads, plus three unnetted fiducials. This tests the released artwork's identities. I did not perform a separate flood-connectivity extraction of all plotted polygons.
- I checked copper, mask and paste apertures, layer polarity and flash locations against the saved land patterns. I counted 3,527 top paste flashes, 3,587 top and 94 bottom mask openings by pad records, including repeated coincident lands. No via center landed in a paste window. Nine were inside the exposed MCU mask opening, T5. No bottom-side assembly stencil is needed.
- The closed Edge.Cuts path has 28 lines and 20 arcs. Centerline bounds x 30–268, y 30–165 give **238 × 135 mm**. The job's 238.05 × 135.05 includes the Ø0.05 plotting stroke. Gerber, drill and placement share the page origin with negative manufacturing Y. The standard nominal 1.6 mm four-layer stack sums to about 1.617 mm in the job. Green, ENIG, 1 oz outer and top-only assembly agree with the board fabrication file.
- PTH table matches **2,789** operations, comprising 2,706 Ø0.30 vias (1,753 Ø0.60 lands, 953 Ø0.50), eight 0.60-wide plated slots, 48 Ø1.00, 24 Ø2.00 and three Ø3.20. NPTH has four Ø0.65 and four Ø3.20. I checked both drill maps, the top assembly PDF and the 12-sheet schematic drawing. The supplied rules include 0.50 minimum mechanical NPTH, 0.15 pad annulus, 0.45 pad hole spacing, 0.28 pad hole clearance, 1 mm text and 0.15 stroke. Project track, via ring and copper-edge limits of 0.15/0.10/0.30 mm are active in addition.
- The 1,112 footprints account for 1,058 placed parts, 44 test pads, seven holes and three fiducials. I expanded all **135** rows of `bom.csv` and compared every designator, quantity, value, footprint, maker, MPN and catalogue ID against the XML fields. No discrepancy. Every placed designator was present once on top and matched X, Y and the board angle. I checked local pin 1/A1 by package family and the angle groups actually used. Final feeder rotation and customer-supplied tray setup remain with the assembler.
- Rating checks included CL31 10 µF/50 V and 22 µF/25 V including C836, the shunt sizes, R222 150 Ω/0.25 W (0.167 W at 5 V), R254 50 mΩ (72 mW at 1.2 A if carrying all of it), and the twelve-step ratings. R601–603, R607/608/610 are 1 W, R604 and each of R605/R639 are 2 W, R606/609/611 are 2 W, R612 is 0.25 W. R605 and R639 share the 1.5 Ω step in series. Rated DC power does not certify repetitive pulses.
- I recomputed the quantity breaks from `mfg/bom/prices.json` using extended line quantities. One, five, ten and 100 units cost **$73.3034, $66.3601, $60.5648, $48.9686** per device for components. This agrees with `mfg/bom/BOM.md` at its published quantities. The snapshot covers five units except the acknowledged customer-supplied NRF54LM20A-QGAA-R7. The LX catalogue model adds “(LX)” to SN74HC194DR. Manufacturer and catalogue ID identify the specified row. I did not re-quote stock or count board, assembly, hardware, case, tax or delivery as electronics.

### Case, fittings and legends

**Solids and machining.** I read the released STEP solids with FreeCAD and measured bounding boxes, surfaces, hole faces and volumes. Shell and base are each one valid solid. The hardware STEP has 35 valid solids. The shell is 248 × 142.5 × 25.2 mm, 174.479 cm³ and 1,105.31 cm². The plate is 248 × 142.5 × 3.5 mm, 119.187 cm³ and 725.89 cm². The two fabrication JSONs agree, one each, 6061-T6 in the notes, dark charcoal type II after bead blasting. The assembled height to the base underside is 27.7 mm and to the feet 30.2 mm.

The cavity, posts and thermal lands can be cut from below. The top, front and rear features can be approached normal to their faces. The base countersinks and foot pockets are accessible. The Ø2.5 pilot holes start at Z 1.6 and end at 10.6. The notes specify M3×0.5-6H thread 7 mm deep, 9 mm drilled. I found no trapped undercut. The posts and lands require local finishing tools, including R2 corners at the small thermal lands and the T8 exceptions. Supply both fabrication notes alongside STEP and the indicated DXFs. STEP alone omits the tapping, contact masking, coplanarity, finish sequence and after-finish tolerances.

**Connector geometry.** I used X right, Z up for a person facing the front. Per channel add 57.2 mm times the zero-based channel index to X below.

| Outside view | Left to right |
|---|---|
| Socket centers at Z 9.7 | X 11.5 VIN yellow J1001, 25.0 GND black J1003, 38.5 VOUT red J1002 |
| Header centered at X 53.52, Z 4.10, upper row | 11 VIN, 9 VIN, 7 GND, 5 GND, 3 VOUT, 1 VOUT |
| Header lower row | 12 D0, 10 D1, 8 D2, 6 D3, 4 GND, 2 GND |

The longer bent pins come from the rear drill row, hence the odd row faces out at the top. Pin 1 is at the upper right. The 16.4 × 6.2 header opening passed a centered 15.24 × 5.08 sharp-corner mating gauge in a FreeCAD common-volume check. Nominal corner clearance is only about 0.14 mm. On a 5.08 mm high housing the R1.6 corner center offsets are 1.02 and 1.04 mm. This leaves 1.6 − √(1.02² + 1.04²) = 0.143 mm. The modeled jack nose Ø9.5 in Ø10.2 has 0.35 mm radial clearance. The molded body has 0.30 mm front clearance. The 12 mm modeled widths leave 1.5 mm between bodies. Single plugs can occupy the 13.5 mm pitch when their adjacent half-widths sum to less than 13.5 mm, allowing additional clearance for tolerance. The [socket family section](https://xonstorage.z8.web.core.windows.net/pdf/amass_242432_apr22_xonlink.pdf#page=1) establishes 24 mm length, 19 mm total height, 6 mm tails and pin spacing. I could not establish body width, nose size, axis tolerance or shroud clearance from that section. Gauge a loose sample and intended single plugs before cutting the shell. The nominal 4 mm live bore is inside an insulating collar. The modeled metal reaches only to Y −1.08 at the front. A 6 mm tail through 1.6 mm board leaves approximately 1.6 mm to the base before solder length variation. Check for proud leads. Rear plug checks are in T8.

**Legend.** I reconstructed LINE, ARC and CIRCLE geometry from all four DXFs and viewed it from outside, including the later top and front updates. The front labels follow the two rows above and the socket order. The top has SRC at D202 and AMM at D203 and repeats per channel. ESR marking occurs only on 1 and 2. D1205, D1102, D1101 and SW1101 align with PWR, FAULT, RUN and USER. The rear uses −X, Z and reads DATA at −172, POWER 15 V/3 A at −119. Bottom uses −X, Y. No additional mirroring is needed.

**Hardware and grounding.** The hardware list accounts for seven standoffs, seven screws, four feet, eleven light pipes and six pieces from one 100 × 100 × 1.5 mm pad sheet. The [971060321 dimensions](https://www.we-online.com/components/products/datasheet/971xx0xx1.pdf#page=1) are 6 mm body, 6 mm stud, 3 mm female depth and 5.5 mm across flats. Stud engagement through a 1.6 mm board is 4.4 mm, leaving 2.6 mm threaded depth unused. Nominal flush M3×6 through the 3.5 mm base engages 2.5 mm, five pitches, with 0.5 mm nominal depth left. The base is Ø3.4 through and Ø6.8 × 90° countersunk. Actual seat depth depends on the [head cone and tolerances](https://www.accu.co.uk/countersunk-socket-head-screws/5422-SSK-M3-6-A2). The hardware STEP includes simplified studs and screws. Check that the heads seat and clamp before bottoming. Four Ø13.2 recesses 1 mm deep receive Ø12.7 × 3.5 feet. The eleven [light pipes](https://www.mouser.com/catalog/specsheets/Dialight_515-120X-XXXXF.pdf) have Ø2.92 bores and Ø3.6 × 0.8 counterbores in the top with the specified finishing allowances. USER has a 2 mm access hole.

H5–H7 are Ø3.2 plated ground holes with exposed Ø5.5 pads both sides at case (4,131), (72.5,131), (234,131). Masking the three rear boss seats, tapped holes and rear countersinks through anodize gives the intended bond through the standoffs and screws. Directly check continuity after finish. Front isolation is covered by T6.

**Seating and insertion.** I reran the copied `mech/checks/fit.py` in three shards against the released board STEP and summarized the results. Of 1,118 component bodies, no hard overlap was flagged with hardware, shell or base. Minimum shell clearance was 0.30 mm at sockets. No hardware-to-shell or hardware-to-base interference was flagged. The script separately tags and skips the PCB slab for component-to-case distances. Its “99 mm” output is a search sentinel. I also reran `insertion.py` at 0.2 mm. Its section model found a path at 5.25° tilt, 2.4 mm shift and 0.65 mm vertical offset before seating. Front first and pipes last is credible. The section search uses rectangular envelopes, omits the attached soft pads and idealizes the collars. It cannot certify 0.2 mm at every real corner or exclude pad scuffing. Remove light pipes before withdrawing the board.

### Evidence I relied on without independently reproducing it

I relied on archived results for tb05/tb06 operating curves, tb13 logic levels, the remainder of tb16 and the channel-4 repetitions. The project's separate Gerber flood test reporting 768 nets, the exact thermal gradient, exact controlled impedance, all vendor model assumptions, every passive's lot limits, assembly yield and live parts availability were not independently established. I checked the BOM data on every line and concentrated external ratings and drawing checks on the critical and orientation-sensitive families above. The fab's minimum run sizes are taken from the order note. The customer-supplied MCU must be physically available for each populated board.

## First measurements on real hardware

- Before power, dry-fit the connectors with adjacent plugs, inspect QFN solder and jack tails, test front isolation and rear bond separately, and check the six pad impressions and screw seating.
- On a current-limited fixture, capture host VBUS current both ways, +12VA, +5VA, VCL_SUP, VREF_ADC, PG_BUF and output enables on 5 V removal, 15 V loss, slow decay and replug. Check real weak-supply dropout.
- Exercise T2 on one channel first, observing both comparator pins, REV_N, AMM_G, OUTG, EVT and reverse charge. Repeat off, unpowered, source and inline with a non-sinking supply. Watch adjacent rails and a 200 nA neighbor.
- Verify CNV and SCK at the far receivers, the U813/U909 hold interval, event exclusion, all 104 bits and sustained 100 ksps over USB High-Speed. Check both plug orientations and simultaneous logic capture.
- On both banks compare scope-integrated resistor power with firmware energy through T1's phase and frequency sweep. Start with short bounded bursts and independent fixture cutoff. Verify true overload, healthy pulses, missing frames and watchdog shutdown before sustained loading.
- After cleaning and calibration, record 200 nA zeros, five range transitions, 0.8/5 V source accuracy, inline drop, 1.2 A peaks and four channels at 1 A in the closed case. Measure hot Q201/Q203 stress first, then their partners, shunts, bank and regulator temperatures, and drift against MCU die temperature.
