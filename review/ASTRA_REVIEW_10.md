# Tenth independent order review

**YES for one assembled prototype run and one milled shell and base.** The Y1–Y9 changes leave the board and machined parts unchanged. Restrict sustained pulse operation before using the prototype. The present instructions permit loads that exceed the input capacitor’s documented ripple rating.

**8 findings · 0 BLOCKING · 1 HIGH · 4 MEDIUM · 3 LOW**

**No new hold before the order.** The two-second restriction excludes the earlier repeating supply steps. The first tests use a current-limited supply and a dummy load. A limit on total ripple at the socket can control the remaining exposure on this hardware. All eight corrections can follow the order.

I reviewed `5541f91965815e72f393d0ccb75130765f85e121` against `151be81b`. The existing order provisions in `mfg/ORDER.md:20–24` still apply. Provide one customer-supplied NRF54LM20A-QGAA-R7 per assembled board. Request fill and cap for the nine U1101 pad vias or obtain the fab’s written acceptance of open vias with first-board X-ray. Check the four VIN capacitor polarities in the placement preview. I have not verified fulfillment of those order provisions.

## Findings

### Z1 · HIGH · The permitted repetitive load exceeds the capacitor ripple rating

**Later, before sustained pulse tests or service.** `DESIGN.md:279–282`, `mfg/ORDER.md:60`, `sim/tb/tb25_vin_ripple.py:6–25`, `sim/out/sch_tb25_vin_ripple.log:12,23–26` and `sim/REPORT.md:2275–2281,2295`. Applies to C247, C347, C447 and C547.

The retry prohibition and two-second spacing exclude the old 3.85 W example. The remaining problem occurs even on a steady supply. At 990 Hz, 0–1.2 A, half duty, 10 µF load, 0.5 Ω and 1.5 µH, tb25 records 0.325 A RMS and a frequency-weighted utilization of 187.1%. The check accepts up to 300%. The [MA series data sheet, revision 2, pp. 1–3](https://pcbparts.dev/mcp/datasheet/C46550464) gives 2.9 A at 100 kHz and 105 °C for MA25V220M6X8, multiplied by 0.05 at 120 Hz to below 1 kHz. This gives **145 mA RMS**. Even the 990 Hz component alone is about **270 mA** in my calculation.

I also combined the two disturbances which tb25 applies separately. A 4.85–5.00 V source with the low half of its 0.15 V ripple coinciding with the load pulse gives about 337 mA at the fundamental. With C247 at +20%, the load alone gives 296 mA at the fundamental. Adding the ripple gives 370 mA, **2.55 times** the rating from that component alone. This assumes the ripple limit applies to the supply as written, with the separately allowed load droop. If the limit applies to the total waveform at the socket under load, the instructions need to say so.

Excess RMS current heats the capacitor internally and leaves continuous life unqualified. My estimate for R284 in the combined +20% case is only 0.023 W. Applying tb25’s loss estimate gives about 11.5 mW in the capacitor, 4.9% of its reference dissipation. The 120 Hz loss tangent and 100 kHz ESR are two specifications at different frequencies. They establish neither the intervening ESR curve nor permission to exceed the rating. I found no evidence of immediate damage or a need to replace this network for the prototype.

**Smallest correction.** Restrict sustained loads to a verified combined current spectrum. For the prototype, a conservative screen is to apply the 0.15 V peak-to-peak limit to total repetitive VIN at the socket, load pulses included, within the rated band. Qualify exceptions with the maker or measurements specific to the intended duty. Keep the isolated step and retry limits. Include a measured current spectrum and a temperature stop criterion in the bench procedure. The ten-minute 1 A, 500 Hz check needs a stated source impedance and duty. My half-duty estimate of the fundamental is 16 mA at 50 mΩ, 141 mA at 0.5 Ω and 236 mA at 1 Ω total resistance, relevant if the previous test resistor is left in place. Remove that test resistor and restore a correctly declared steady source before this check.

### Z2 · MEDIUM · The two definitions of U give different arming decisions

**Later, before implementing the host prompt or connecting a sensitive load.** `DESIGN.md:221–223,276–278`, `mfg/ORDER.md:60`, `sim/tb/tb24_ammeter_rules.py:73–76`, `sim/out/sch_tb24_ammeter_rules_checks.csv:87–92`. Rule 7, the new warning and the initial bench instruction use the highest unloaded voltage. The very next bullet in Limits defines U as loaded socket voltage and tells the operator to increase the supply for lead drop.

The saved 1.8 V, 0.97 Ω case reaches 0.8296 V at VIN under 1 A. Entering 0.83 V instead of 1.8 V changes the DAC target from 2.028 to 0.9998 V and the high threshold from 1.8798 to 0.88943 V. With 0.8 V entered the saved case reaches **1.593 V** at release. A load selected for the depressed reading could be overstressed. The test deliberately misdeclares U. It does not show failure with the prescribed unloaded measurement and a load rated accordingly.

**Smallest correction.** Call the loaded quantity VIN under load. Reserve U for the highest unloaded voltage including supply adjustment and ripple. Recheck and redeclare it after compensation for lead drop. Keep the separate transient withstand check in line 276.

### Z3 · MEDIUM · A calibrated bank can trip at a printed continuous current

**Later, before enabling the table in firmware.** `DESIGN.md:85,88,94,103–104,114–116,238–245,265`, `sim/fw_rules.py:33–50,77–104`, `sim/tb/tb20_firmware_rules.py:200–240`, `sim/REPORT.md:1469`. The nominal scan multiplies the bank resistance by 1.01 **after** selection to obtain the voltage. It omits the calibrated conductances when picking branches and initializing the heat counter. Calibration can change the winning branch set.

I generated the 14 exact terminal resistances for a 65 mΩ path, 18.5 mΩ remaining, all resistors +1% and 16.7 mΩ switches. I passed them through `calibrate()`, `setting()` and `Source`. At **0.832 Ω requested, 5 V**, the table gives **0.75 A**. Nominal selection uses branches 5–12 and permits 0.76 A. Calibrated selection uses **4, 10, 11, 12**, reports **0.818515 Ω** and permits **0.34 A**. With exact voltages at 0.75 A the terminal is at 4.386114 V. The R604 counter uses 3.46884 W against 1.90 W and trips on tick **510** at 0.8 J excess. The steady dissipation calculated in R604 is only 0.404 W. This is nuisance shutdown. At +0.6% the trip is at tick 511. I used the requested value to index the row, as tb20 does.

The same +1% case with the additional 4 mΩ on branches 1, 3 and 6 used in tb09 gives a minimum uncompensated 121.299 mΩ. Request **121 mΩ at 5 V** and the picker uses compensation, reports 123.262 mΩ and permits 0.43 A. Both requested and displayed resistance fall inside the **0.76 A** row. At that current the bank counter sees 4.28953 W and trips at **103.616 s**. The scan assumes compensation is off from 120 mΩ up. The joint voltage calibration cannot cure either example.

**Smallest correction.** Make the calibrated per-unit current authoritative throughout, label the table as nominal or recompute conservative rows over tolerances, and test with the same measured conductances throughout selection and counting. Include the two transition regions above.

### Z4 · MEDIUM · The calibration test uses a current the fixture does not supply

**Later, before calibrating channels 1 and 2.** `DESIGN.md:265`, `sim/tb/tb09_esr.py:63–66,77–85`, `sim/netlists/sch_tb09_cal_b12.cir:215,224,261–264,269`, `sim/REPORT.md:680`. The bypass-off algebra works. The test divides the voltage change by the internal current through VIS. Rule 16 uses the known external load current. These differ while the load capacitor supplies part of the step.

For branch 12, R612 is 222.2 Ω in this deck. The 6.818 mA fixture ramps up at 2 ms in 10 µs, and the loaded reading averages 6–7 ms. With 10 µF and about 222.27 Ω the time constant is 2.22 ms. My first-order calculation gives a mean internal current of **5.91 mA** in that window. The estimated 1.313 V drop divided by fixture current would indicate **192.6 Ω**, about **13.3% low**. Even a window 9–10 ms after the step leaves about 1.4% residual. This is a settling calculation for the test fixture, independent of the saved branch fit. The 15 subsequent setting checks stop at 10 Ω.

**Smallest correction.** Wait for a stable reading, allowing at least eight actual RC time constants on the large branches, then divide by the fixture current. For this test start the averaging window at least 18 ms after the branch 12 step. Repeat at 100 and 220 Ω with the same external-current method.

### Z5 · MEDIUM · The power-up procedure tests the heat bound before establishing its inputs

**Later, before first power-up.** `mfg/ORDER.md:56–62`, `DESIGN.md:238–245,262–267`, `sim/tb/tb20_firmware_rules.py:235–240`. The specified sequence tests both banks in measurement step 4 and first calibrates in step 5. Rule 12 now relies on the path, remaining resistance, twelve conductances and joint voltage corrections. The ammeter check in step 3 also uses VMON.

As a check of sensitivity, at 4.2 V, 75 mΩ, 0.15 A and 10 mΩ remaining, I get 2.044 W counted with exact voltage readings and the 1% resistance increment in tb20’s table model. With the old −28 mV setpoint and −28 mV monitor errors it counts **4.829 W**, enough to reach 30 J excess in **36.2 s**. A comparison before calibration can wrongly fail a board or give false confidence in a protection limit. This example illustrates a measurement error, with no evidence of damage from the prescribed short pulses.

**Smallest correction.** After checking rails and acquisition, establish the voltage corrections before testing trip thresholds. Complete the fixture measurements of rule 16 before accepting rule 12. Keep the initial pulses externally limited and verify the applied voltages independently.

### Z6 · LOW · The new spacing bounds still describe nominal branches

**Later, before publishing setting guarantees.** `DESIGN.md:28,84–86,114`, `sim/tb/tb09_esr.py:10–17,55,78–81`, `sim/fw_rules.py:46–50,99–104`, `sim/make_report.py:101,109`, `sim/REPORT.md:670,678`. The grid uses nominal `CODE_R` and passes no measured conductances. At 50 mΩ it adds 27 selected midpoints out of 4,094 gaps. This catches the large nominal gaps. It does not establish the bounds for every calibrated unit.

I sorted all 4,095 parallel combinations, then called `setting()` at whole milliohms. The last two examples use the rounded resistance vector and 58.08 mΩ path printed by tb09 at `sim/out/sch_tb09_esr.log:12–14`. The first changes only R610, a [47 Ω ±5% part](https://www.tme.eu/en/details/smd2512-47r/smd-resistors/royalohm/25121wj0470t4e/) in `mfg/quad_power_profiler/bom.csv:92`.

| Unit | Request | Adjacent choices in Ω | Absolute error | Claimed |
|---|---:|---:|---:|---:|
| 50 mΩ path, R610 −5% | 9.899 Ω | 9.51920 and 10.27903 | 3.837% | 3.4% |
| tb09 unit | 35.524 Ω | 32.03527 and 39.01339 | 9.821% | 9.7% |
| tb09 unit | 160.595 Ω | 99.02648 and 222.16258 | 38.337% | 38% |

There is also an endpoint refusal. With the second Z3 bank, 65 mΩ path and 19.5 mΩ remaining, the path corner used in tb09’s nominal grid, the compensated minimum is 75.799 mΩ. The 0.99 cutoff is 75.041 mΩ. At 4.2 V the reference refuses 75 mΩ and accepts 76 mΩ. This is a constructed tolerance case. It establishes a refusal in the reference without predicting production yield.

**Smallest correction.** Label nominal spacing and minima as such, compute the actual endpoints and gaps from each calibration, and include the calibrated vector and corner cases in the grid. Carry the 5 V qualification into the generated summary at line 670. Keep the per-unit current display.

### Z7 · LOW · The stiff-supply tests do not enforce the revised voltage and trip claims

**Later, before acceptance testing.** `DESIGN.md:222–224,277`, `sim/tb/tb24_ammeter_rules.py:1–2,68–76,101–104`, `sim/fw_rules.py:14,128–145`, `sim/out/sch_tb24_ammeter_rules_checks.csv:70`. The text allows 80 mV over the start target when VIN stays above it. The pulse assertion allows 100 mV. At U = 0.8 V those limits are **1.048 and 1.068 V**. The saved 30.84% rise gives about **1.0467 V**, inside both. A future 1.060 V regression would pass. For 1.8 and 3.3 V, target plus 80 mV gives 2.108 and 3.698 V. The stated 2.03 and 3.67 V need to be identified as examples if retained.

The trip margin also omits the bank bypass. All 59 saved tb24 decks have `VIS vs viso 0`, including the new `sim/netlists/sch_tb24_cf10.cir:215`. At U = 0.8 V the 1 A margin in `sim/tb/tb24_ammeter_rules.py:128–129` is 0.99 × 0.968 − 0.065 − 0.030 − 0.8588 = 4.52 mV. The 65 mΩ path excludes Q601 under the new definition. Subtracting the extra 3.86 mV in the two tb06 0.8 V rows leaves **0.66 mV**, below the test's 3 mV minimum. This is a sensitivity check using the observed differential. It does not establish a missed trip on a physical board.

`DESIGN.md:277` also promises physical shutdown 3 ms after the voltage shows. In RUN with U = 0.8 V and clear flags, I fed 13 readings at 0.80 V and seven at 0.96 V, all terminal-referred. Their 0.856 V mean is below 0.8588 V. Three subsequent all-high rows latch at 4 ms from the first row's start, about 3.3 ms after the rise, with up to another 1 ms to the strobe. A flag at a row end resets the high count.

**Smallest correction.** Use the same voltage allowance in the test and instructions, distinguish sampled peaks from bounds, and specify three consecutive qualifying means plus the strobe delay. Include the bypass in bank-channel inputs and in the margin calculation. Keep the sag cases separate. Remove the unconditional ceiling from the tb24 header.

### Z8 · LOW · The 8 mm square needs trimming to isolate the high resistor

**Later, at first assembly.** `mech/hardware.csv:7`, `mech/ENCLOSURE.md:32,52–58`, `mfg/ORDER.md:46`, `mfg/quad_power_profiler/positions.csv:443,456,852–854,865–867`. The new 1 mm stock is present. An untrimmed 8 × 8 mm piece centered on R601 at X = 60.50 mm spans **56.50–64.50 mm**. It crosses the centers of R603 at 56.55 mm and Q601 at 64.35 mm. The same offsets apply at R701. The neighboring center spacings are 3.95 and 3.85 mm. An intact square could bridge the cuts or overlap the adjacent 1.5 mm pad and defeat the independent fit.

**Smallest correction.** Identify 8 × 8 mm as stock. Trim to match the isolated opening, about 3.9 mm wide between pitch midlines, checking the actual bodies and gap. Retain both-face witness checks and rim seating without force. No cut to the metal is indicated.

## Disposition of the ninth review

These judgments cover the specific responses in `review/RESOLUTION.md:29–37`. An order can proceed while a documentation or verification issue remains open.

| Item | Disposition | Basis |
|---|---|---|
| Y1 | **Not closed** | The unconditional ceiling is withdrawn and the new sag tests expose the transient. The two U definitions conflict and the retained promises do not match the test criteria. See Z2 and Z7. |
| Y2 | **Not closed** | The two-second spacing, retry ban and off-state warning address the original supply cycling. The separate permission for unlimited load pulses still allows overrating. See Z1. |
| Y3 | **Closed** for bypass and branch extraction | Rule 16 isolates the bank and the 14-input computation recovers the three quantities required. Z4 limits the evidence for a real fixture. Z3 covers use of the results. |
| Y4 | **Closed** for joint voltage errors | Six calibration points and three checks now constrain setpoint error and combined error, with 20 mV at acceptance plus 10 mV for drift. The 169 allowed pairs passed the reference calculation. Z3 has zero voltage error. Z5 concerns test order. |
| Y5 | **Closed** | Rule 7 and `sim/REPORT.md:357,401–407` distinguish decision and strobe. The gap and post-opening returns are both present. |
| Y6 | **Not closed** | The nominal large gaps and the 5 V per-unit row are corrected. The calibrated-grid and endpoint promises fail in Z6. |
| Y7 | **Closed** | All 36 channel 1 inputs in tb06 select just Q601. All 36 channel 4 inputs use the direct path. The two drop ranges now reflect that distinction. |
| Y8 | **Closed** | Both bare `tb06_lost` deck/log pairs are absent. The eight remaining long, short, gap and off decks have 0.12 Ω at R284 or R584 and the revised DAC drive. |
| Y9 | **Closed** for the missing material | All three lists include the thin option and assembly calls for marks on both faces. Z8 concerns the cut size. |

## What I verified

**Files and scope.** I compared the Git trees at the two requested commits, including the generated directories. The later restart snapshot adds only a draft of this report. No file under `boards/` changed. The only changes under `mfg/` and `mech/` are `ORDER.md`, `ENCLOSURE.md` and `hardware.csv`. This confirms unchanged schematic, parts, values, tracks, zones, positions, Gerbers, drills, assembly outputs and machining data. I used the existing BOM and placement rows to check the new claims. I relied on review 9 for the underlying board and case review.

**Saved results.** In a private archive under `/tmp`, I counted 2,375 PASS rows across 35 tables. Of these, 502 are in the six tables for tb06 on channels 1 and 4, tb09, tb20, tb24 and tb25. I matched 388 circuit input files to their logs for those runs and regenerated `sim/REPORT.md` byte for byte with `make_report.py`. I inspected the input connections, control levels and timing. The KiCad simulation tool declined the temporary project path. I left the live projects alone. The following circuit outputs come from the saved tables, without an independent transient rerun.

- **tb24** records 1.193, 1.593, 1.818, 1.888 and 1.944 V with 0.8 V declared, 4.291 V with 3.3 V declared and 1.458 V on the reconnect. All seven end latched for high supply. The stiff 5 V case with 0.1 µF and 1.2 A is in Z7. See `sim/out/sch_tb24_ammeter_rules_checks.csv:70,81–122`.
- **tb06** drops at 1 A are 68.82, 71.61 and 75.35 mV on channel 1 versus 64.96, 67.37 and 70.64 mV on channel 4 at 0.8, 3.3 and 5 V. Loss starts at 2 ms, the latest sampled decision is at 5.7 ms and the control opens at 6.7 ms. Return at 6.0 ms gives 4.938 and 4.940 V, above 4 V for about 0.715 ms. Return at 7.7 ms gives less than 0.03 µV at the output.
- **tb09** reports 58.08 mΩ fixed and 11.21 mΩ compensated. I checked LOCK and bypass-off in the 14 calibration decks and 15 follow-up decks. The reported maximum discrepancies against selected resistance are 0.01536% uncompensated and 0.01035% compensated. They concern the single simulated unit and those 15 selections.

**Independent calculations.** I used the copied `sim/fw_rules.py` and independent numerical checks, limiting computation to 16 cores. No instrument was measured.

- I synthesized 1,000 exact 14-reading sets with different branch and path values. For single-branch readings A and B and parallel reading P, the common path is `P − √((A − P)(B − P))`. Subtract the change in P under compensation to get the remaining path. The largest absolute path error was below 10⁻¹⁵ Ω, and the recovered conductances had less than 10⁻¹⁵ relative error. This checks the algebra with exact inputs. Z4 considers settling separately.
- I exercised the picker and protection counters at the cases above. I repeated the tb20 signed-error calculation at 75 mΩ, 4.2 V and 0.15 A. All 169 pairs on its 5 mV grid with both absolute setpoint error and absolute summed error ≤30 mV left the counters stationary. The minimum calculated bound ratio was 1.000. I also tested the −28/−28 mV pair. Calibrated drift and interpolation remain to measure.
- With nominal branches and 50 mΩ path the large midpoint errors are 3.3087%, 9.6421% and 37.4844%. At 5 V the reference refused 13 of 225 requests at 75–89 mΩ across the five paths and three compensation offsets, all below 80 mΩ. At 75 mΩ with nominal compensation it refused 50 mΩ path and permitted 0.10 and 0.23 A at 56.5 and 65 mΩ respectively.
- For Z1 I solved the linear circuit at odd harmonics through 1,999 of a half-duty waveform with 1 µs edges. I used 0.5 Ω, 1.5 µH shunted by 50 Ω, 0.12 Ω plus 28 mΩ ESR, C247, 100 nF and 2.2 kΩ at VIN, a 10 mΩ conducting pair, 16 µF at VREG, 60 mΩ downstream and a 10 µF load with 10 mΩ ESR. The conducting path is an approximation. I get 0.324 A RMS and 187.1% weighted at 990 Hz without supply ripple, close to the saved 0.325 A and 187.1%. Raising assumed ESR to 73 mΩ still gives 358 mA fundamental in the combined +20% case. I used the fundamental alone for the rating comparison. The maker's frequency table covers 120 Hz to below 300 kHz. The test extends its outer factors beyond that band.
- The proposed socket screen follows from the total AC RMS being at most 75 mV for a 150 mV peak-to-peak waveform. In the series RC model with 264 µF and 0.12 Ω, the largest ratio of branch current to rating per volt occurs just below 1 kHz. There the impedance approaches 0.615 Ω, giving about 122 mA for 75 mV. The upper bands have lower normalized gain. Summing squared harmonics gives a utilization bound of about 85% within the specified band. Use measured branch current for significant energy outside it.

**To measure on the prototype.** Use the 10 V-rated dummy load first. Confirm socket and load peaks, the physical strobe, capacitor current and temperature, calibrated terminal drops and the bank protection comparison. Check the trimmed pads for contact and a fully seated rim. These checks affect permission to use the functions. I found no new fabrication reason to wait for them. No order, upload or design change was made.
