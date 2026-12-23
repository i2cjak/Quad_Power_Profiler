# Sixth independent release review · Quad Power Profiler

**NO. Hold the assembled prototype run and the combined order.** In simulation the protection task can continue feeding the watchdog while a 2 W bank resistor dissipates 2.254 W. A live input step can also leave a 5 V load above 6 V for milliseconds. The last ADC data link has an unresolved setup risk that could require a board change.

| BLOCKING | HIGH | MEDIUM | LOW | Total |
|---:|---:|---:|---:|---:|
| 1 | 2 | 4 | 2 | 9 |

I reviewed `master` at `c70745a04e9604eb97b9de38b35112827fd1548f` against `0b80a49a`, including the fifth-review answers in `review/RESOLUTION.md:18–31`. Scope is one prototype run and one shell/base set. The order note specifies five bare boards, at least two assembled. I evaluated the specified firmware and its executable reference. All waveforms and times below come from models or calculations. There were no measurements on a physical instrument.

**Release decision.** Fix U1 and retest the published operating envelope. Resolve U2 and U3 before freezing copper. Account for the additional via in U6 before assembly. The case is millable and passes nominal fit. I would add a finished-window acceptance check for U7 before releasing the shell separately. No change to the base is indicated.

U1101 remains customer supplied, one NRF54LM20A-QGAA-R7 per populated board. Confirm physical availability and the fab's via process before placing the run. These are existing procurement conditions. I placed no orders and contacted no shop.

## Findings

Locations use board coordinates in mm from above. Case coordinates are X = x − 30, Y = 165 − y, Z up from board underside. The board and Gerber paths below start at `boards/quad_power_profiler/` and `mfg/quad_power_profiler/gerbers/` respectively. Channel 1's analog circuit repeats on 2–4. The 600-series bank repeats in the 700s.

### U1 · BLOCKING · A synchronous overload still defeats rule 12

**Where.** `DESIGN.md:71–73,87–88,199,207–212`, `sim/fw_rules.py:32–33,48,67–79`, `sim/tb/tb20_firmware_rules.py:35–43,130–133`. VSNS1 → R604 → Q605 → VISO1, and R704/Q705 on channel 2. The [RLH25FEER750 ordering code and ratings](https://pcbparts.dev/mcp/datasheet/C7421578) give 0.75 Ω, 2 W.

**Why it fails.** Mean voltage times a true upper bound on instantaneous voltage is a valid bound for nonnegative voltage. The peak used here falls from 4.7 A to 1.4 A after 200 ms with all frames valid and within 20 mA. A load synchronous with CNV can satisfy both tests at almost any sampled current. The filtered voltage still gives a good mean. It cannot justify the reduction in peak. The HOT sweep uses 20.3, 100.7, 301 and 1003 kHz, requires spread above 25 mA and checks the bound with `calm=False`. It never exercises this transition with a synchronous overload.

**Reproduction.** Use the running-clock, sampled ADC fixture in the A/B replay below. At 5 V, `pick(0.75,5)` selects G4, G7 and G12, nominally 0.736914 Ω including the path. Use 1 nF with 10 mΩ in series at OUT. Replace the load by the following. This is the test's own 3.1 A accidental overload at 40% duty, moved to exactly 100 kHz. The peaks exceed the normal operating specification.

```spice
VCX cx 0 PULSE(0 1 2000u 0.05u 0.05u 3.95u 10u)
BPX out 0 I=V(cx)*3.1*0.5*(1+tanh((V(out)-0.2)*30))+V(out)*1e-6
```

Integrate `(V(vs) − V(net__q605_d))² / 0.75` over 5–10 ms. VIS is a zero-volt current probe between vs and esr. The second row changes 3.1 to 3.6 and 3.95u to 2.65u. Both runs used 50 ns maximum steps and relative tolerance 0.001.

| Quantity | 3.1 A pulse | 3.6 A pulse |
|---|---:|---:|
| Mean / peak bank current, A | 1.2400 / 3.0988 | 0.9720 / 3.5967 |
| Minimum VOUT / mean 4 × VMON, V | 2.472 / 4.082 | 2.073 / 4.281 |
| Current seen in 500 of 500 valid frames, mA | 74.477–74.478 | 28.778 |
| Actual R604 dissipation, W | **2.25384** | **2.04553** |
| Rule estimate before / after 200 ms, W | 3.57046 / **1.06354** | 2.82329 / **0.84098** |
| Maximum accumulated excess, J | 0.33361 | 0.18428 |
| Output after 20,001 protection ticks | On | On |

EVT stayed below 21 µV and FLT_N above 3.298 V in the settled interval. The other two branches in the first run dissipated 0.2840 and 0.00805 W. At relative tolerance 0.0003 the second result was 2.04548 W. I repeated the last five measured millisecond rows through `Source.tick`, independently of the accelerated `decide` loop. The R604 counter fell back to zero in both runs. This extrapolates a periodic steady load from 10.01 ms of analog simulation.

**Effect.** The rule allows 0.8 J above 1.9 W. True power consumes that in 2.26 s and 5.50 s respectively. The watchdog sees a functioning task indefinitely. This violates the agreed requirement for firmware and watchdog to end branch overloads, even with mean current below 1 A in the second case. The failure is the missing shutdown. Temperature and time to damage remain to measure.

**Smallest correction.** Retain the fault-capable peak until independent evidence bounds the peak more tightly. Validate the 4.7 A ceiling over tolerances. Keep all twelve steps and the existing counters. In a scratch replay forcing `heat(vt, False)`, the first run tripped at 0.482 s. Add synchronous HOT tests with the actual state transition, phase offsets and slow beats, checking integrated branch energy through switch-off and watchdog delay. Recompute service limits with that rule (U4).

### U2 · HIGH · A live VIN step holds the load above 6 V for milliseconds

**Where.** `DESIGN.md:69,196–198,237`, `sim/tb/tb21_reverse_detector.py:19–22,34–68,96–102,113–121`, `sim/REPORT.md:98,1627,1699,1740`. U214.2/.3, D214, U208D, Q203/Q204, Q213/Q214 and J1002. The [AiP3206 specification](https://pcbparts.dev/mcp/datasheet/C52994643) gives a common-mode upper limit of VCC + 0.2 V and an absolute input limit of VCC + 0.5 V.

**Evidence.** I extended the transient end time to 9 ms in copies of `sim/netlists/sch_tb21_live_0p8_5p0_1500_10.cir` and `sch_tb21_wrong_{1,0}_0p8_1500_none_2p4.cir`, retaining the 50 ns maximum step. VIN steps from 0.8 to 5 V in 1 µs at 2 ms through 50 mΩ and 1.5 µH with 50 Ω across the lead inductance. The 10 mA DUT has 10 µF with 10 mΩ ESR. There is no imposed reversal. +5VA is 5 V. I measured VOUT at the load, and integrated time with the lower of the two comparator inputs above 5.2 V.

| 1.5 µH case | VOUT peak | Time above 6 V | Both inputs above 5.2 V | Highest input |
|---|---:|---:|---:|---:|
| Ordinary model, 27 °C | 7.236 V | 3.025 ms | 4.935 ms | 5.341 V |
| High forward voltage clamp, 0 °C | 7.255 V | 3.071 ms | 5.059 ms | 5.418 V |
| Forced silent during excursion, high forward voltage clamp | 7.627 V | 3.430 ms | 5.403 ms | 5.385 V |
| Forced false trip during excursion, same clamp | 5.210 V | 0 | 0.854 µs | 5.358 V |

With the ordinary model VOUT was 7.081, 6.833, 6.423 and 4.994 V at 0.4, 1, 2 and 7 ms after the step. It exceeded 5.5 V for 4.265 ms. At 0.5 µH I still measured a 6.631 V peak and 1.556 ms above 6 V. The corresponding silent run had both inputs above range for 3.120 ms. The extended 0.5 µH false-trip run aborted at 2.680 ms simulation time and is excluded.

**Why the two answers are insufficient.** The forced step runs end at 2.4 ms, just 400 µs after the step. The published 392.2 and 388 µs durations end at that boundary. Both extended silent runs exceed the test's own 1,000 µs ceiling. The ordinary live test also stops early, 1 ms after the step, and scores the comparator pins without scoring load voltage. The forced model switches only when both pins are high, filters that condition and assumes about 23 µs of recovery after a sustained excursion. The forced step matrix covers 0.8 → 5 V, 10 µF and two lead values, a subset of `LV`. Opening under current changes the next excursion. Constant outputs do not establish a bound on delayed transitions or recovery.

I also held the detector silent throughout separate 4 ms runs, with 100 ns maximum steps. At 0.5 µH a 3 A, 20 µs reversal starting 5 µs after the step gave 3.209 A reverse peak and 10.46 µC back into the supply. At 1.5 µH a stiff 5.5 V source starting 20 µs after the step gave 2.171 A and 20.69 µC. These support the slower protection path in those cases. They leave the load overvoltage unresolved. In a separate 1.5 µH run switching from silent to false at +14 µs, VIN reached 18.33 V versus 10.01 V with the silent response.

**Effect.** Lead energy charges C214/C218 (8 µF each in this model) and the DUT. Reverse isolation limits discharge into VIN, so a light load can retain the excess long after the initial ringing. Total EVT high time in the nominal run was only 278 µs, insufficient for rule 8a's continuous 1 ms. A connected 5 V DUT can receive substantially more voltage for far longer than the stated roughly 10 µs. I found no violation of the comparator's 5.5 V absolute input limit in these runs. DUT damage depends on its ratings.

**Smallest correction.** Require disarm before fast live supply changes pending qualification. Extend tb21 through recovery with a terminal voltage versus time acceptance limit, including fast returns, light loads and delayed detector changes. Establish a safe live slew/lead envelope with a fixture or damp the path for the required envelope. Keep the approved firmware hot-plug architecture.

### U3 · HIGH · SDO4 rings back through the receiving threshold after the test declares the bit valid

**Where.** U810.7 → U802.10, `plan/netlist_reviewed.txt:41`, `sim/tb/tb22_clock_edges.py:67–83,92–99`, `sim/REPORT.md:1833,1882`. SDO4 is the half-cycle hop. It has no series resistor. Its back trace alone is 110.084 mm, including 77.034 mm with neither GND nor VSYS fill immediately above. One such stretch is 41.42 mm at x 145.31–186.69, y about 47.

**Evidence.** The test takes the last valid level only for the 60 Ω, 3 ns driver. For 15 Ω, 1 ns it measures first arrival, unused for this hop. I replayed `sim/netlists/sch_tb22_data7_71_151_0.cir`. For a rise starting at 5 ns, U802.10 crossed 1.65 V at about 6.42, 9.57, 10.83, 14.62 and 15.07 ns. It was last below 2.31 V **14.72 ns after launch**, versus 3.45 ns for the slow driver. At 64/126 Ω line impedances it still took 14.36 ns. With an illustrative negative clamp (10 pA, n = 1.1, 4 Ω, 0.2 pF), I obtained 14.87 ns, and 6.31 ns with a 30 Ω, 1.5 ns source and 1.7 pF receiver. Removing duplicate modeled via transitions still gave 14.90 ns in the multi-cycle test.

The half cycle is 39.0625 ns. Allowing 23 ns clock-to-data, 6 ns SER setup and 4.73 ns adverse clock skew leaves **5.33 ns** for this line. Testing both driver speeds for final settling changes the screening margin from the published +2.387 ns to about −9.4 ns. The lossless unclamped model reaches −2.90 to +6.19 V. Those extrema show the need for real output, loss and clamp models. They are unreliable as pin-voltage predictions. Maximum clock-to-data and fastest slew may be correlated, and the data-sheet load and line delay overlap. This is a specific risk, with no claim that every unit fails.

**Effect.** A late or ambiguous SER bit enters the five-register chain and can corrupt ADC words while the frame length and range tags look correct. Adjusting MCU sampling delay cannot repair a bit already captured incorrectly.

**Smallest correction.** Provide source damping close to U810.7 and score both polarities through final settling for **every** driver corner. An illustrative additional 60 Ω reduced the worst rising settling times to 1.90 ns fast and 4.25 ns slow with the same clamp. Select the value using credible I/O loads and skew, then verify at U802.10 relative to U802.2.

### U4 · MEDIUM · A normal pulsed load below the published continuous limit trips

**Where.** `DESIGN.md:88–102,228`, `sim/fw_rules.py:86–91`, `sim/tb/tb20_firmware_rules.py:224–240`. R606/R609 and R604/R607/R612.

**Evidence.** I used the A/B circuit with 10 µF and 10 mΩ at OUT, a 12.01 ms run, 1 µs rise and fall, 499 µs flat, period 1 ms from 2 ms. Replace VCX by `PULSE(0.24 0.798 2000u 1u 1u 499u 1000u)` and set the BPX multiplier to 1. At 4.2 V, 3 Ω, rule 11 chose G6 + G9 (2.97074 Ω). Measured mean 0.519003 A is below the listed 0.52 A. Peak was 0.79824 A, VOUT stayed above 1.822 V, mean 4 × VMON was 2.65726 V and all 500 settled frames counted. The two resistors dissipated 0.8611 and 0.1195 W. Rule 12 charged R606 at 1.90697 W against its 1.900 W counter threshold. Repeating the final five rows through `Source.tick` gave a branch trip at **114.835 s** with zero added measurement error.

`permitted()` returns 0.517394 A, rounded up. The bench tries 98.5% of the unrounded value with ideal terminal voltage for up to 40 s. At 5 V, 0.75 Ω, a second load of 0.27–0.99 A averaged 0.630005 A against 0.64 A allowed. Actual R604 power was 0.3087 W. It ran for 150 s in replay at nominal calibration. Subtracting 20 mV from reconstructed 4 × VMON, within rule 16, caused a trip at **17.192 s**.

**Effect and smallest correction.** An otherwise healthy DUT loses power mid-run. Recompute after U1, reserve margin for both directions of calibration and component error, and round continuous limits down. At the displayed endpoint check that excess energy per period is nonpositive after transients. A short timed pass misses slow accumulation.

### U5 · MEDIUM · The timing calculation assigns extra vias and treats an assumed threshold spread as a limit

**Where.** `plan/clock_lines.py:28–32,54–62`, `sim/models/clock_lines.json`, `sim/tb/tb22_clock_edges.py:35–50,67–76,89–105`, `review/PCB_CHECKS.md:61–80`.

**Evidence.** The extractor joins every nearby vertex to the first vertex as a new via. Same-layer vertices contribute another 1 nH and 0.5 pF apiece. ADC_SCK, CNV and SDO4 have 15, 15 and 2 physical vias, versus 19, 18 and 4 modeled transitions. It also looks up In2 fill for every non-front track, including 144.27 mm of RCLK routed on In2 itself. A continuous gap can span several line pieces. Using the extractor's GND/VSYS definition on the merged back trace gives a 5.024 mm ADC_SCK gap near (200.30, 48.11) to (204.60, 49.30), versus 3.5 mm quoted. The 80% and 85% ground figures combine both adjacent reference layers.

The timing test assumes all ADC and register switching points fall in 1.35–1.95 V. The converter and register guarantee logic levels at 0.3 and 0.7 of the rail. I found no guarantee for the narrower band. My re-extraction with one via per layer change, same-layer joins and 0.05 mm sampling moved the MCU hold screen from +0.78 to +0.67 ns. A wider sensitivity test lost the hold margin on each same-edge link. Details and limitations are below.

**Effect and smallest correction.** Extra modeled loading can create artificial delay on links that rely on a minimum delay. Input threshold or load variation can consume the remaining hold margin. Classify actual layer pairs, count one transition per physical crossing, merge adjacent gaps, and label the threshold assumption. Correct the 2 ns fast falling-edge time origin described below. Validate a timing window for the fitted I/O over voltage, temperature and tolerances. The sensitivity test alone does not establish a silicon failure.

### U6 · MEDIUM · A new open drill sits in the SWD header paste

**Where.** J1102.3 GND, `quad_power_profiler.kicad_pcb:343267–343273`, via `dd1f3619-da7f-45a4-9fad-a7bd199f8a20`. Gerber set `-F_Cu.gtl:6699–6701,14173`, `-F_Paste.gtp:3525`, `-F_Mask.gts:3668` and `-PTH.drl:2292`.

**Evidence.** The Ø0.30 drill in a Ø0.50 land is at (227.20, 50.18). Pad and paste center are (227.30, 50.12) with a 2.40 × 0.74 mm opening. Even the short direction has 0.37 − 0.06 − 0.15 = 0.16 mm left. The entire drill is inside paste. This was the only via drill intersecting front paste in my scan of the release set. It was absent there at the baseline. Back mask does not fill the barrel. The order exception covers only U1101.

**Effect and smallest correction.** Solder can wick from this surface-mount header foot during reflow, weakening an SWD ground joint under cable load. Move the via outside the mask and paste opening with a short connection, or include it explicitly in the fill-and-cap order and inspect the joint.

### U7 · MEDIUM · A finished header window can meet the notes and reject the specified gauge

**Where.** `mech/enclosure_shell.fab.json:6,10–15`, `mech/checks/fit.py:30–33`, `mech/ENCLOSURE.md:23–27`. The four 16.4 × 6.2 mm R1.6 front windows are at X 53.52, 110.72, 167.92 and 225.12.

**Evidence.** The 15.24 × 5.08 sharp gauge is centered at Z 4.14, the window at 4.10. Nominal clearance is 1.6 − hypot(1.02, 1.08) = 0.114 mm. I interpreted the general 0.1 mm tolerance as applying to size, with a separate 0.1 mm positional allowance as written. Take width and height each 0.10 mm undersize and move the opening 0.07 mm left and down, only 0.099 mm radially. The top right corner then needs hypot(1.14, 1.20) = 1.655 mm. **Interference is 0.055 mm** even with a perfectly placed board. In FreeCAD the equivalent gauge expanded by 0.05 mm per side and shifted +0.07 mm per axis intersected the first opening by 0.00808 mm³.

**Effect and smallest correction.** A square housing can catch despite an acceptable inspection by dimensions. Actual housing radii and assembly float could help. Require a through-gauge after finish registered to the board mounting datums, or control the minimum finished profile and position together. The rear USB openings pass the corresponding test.

### U8 · LOW · The two resistor pads have different compression from the four FET pads

**Where.** `mech/ENCLOSURE.md:32–38`, `review/RESOLUTION.md:28`, `mech/enclosure_hardware.step` and `mech/enclosure_shell.step`.

**Evidence and effect.** The corrected part list and centers agree. The four FET seats are at Z 3.50 over Z 2.20 bodies. The two 54 × 8 mm strips at X 32.70/89.90, Y 47.60 reach **3.35** over Z 2.20 resistor bodies. Thus the model compresses 1.5 mm stock by **23.3%** at the banks (1.15 mm gap) and 13.3% at the FETs (1.30 mm gap). Applying 13% to all six gives the wrong expectation for seating force and witness marks.

**Smallest correction.** Separate the two modeled gaps in the table, keep the real FET estimate separate, and check all six impressions on assembly.

### U9 · LOW · The release summaries mix revisions and test populations

**Where and evidence.**

- `DESIGN.md:5,19` still says 1,058 parts and $73.30/$60.56/$48.97 at 1/10/100 units. The placed BOM gives 1,071 and $73.96/$61.22/$49.43.
- `DESIGN.md:117,265` gives 0.8 ns converter alignment and at most 0.3 ns late receiving clock. `sim/REPORT.md:1850–1888` gives 1.286 ns even at equal thresholds and up to 5.464 ns of clock difference with threshold spread. The blanket 8 ns setup claim omits the published 2.387 ns half-cycle result and 7.348 ns MCU result.
- `sim/make_report.py:165` and `sim/REPORT.md:1383–1387,1438–1442` say both old loads run uninterrupted. The first is explicitly expected to shut off, with a published 2.681 s result. The task takes 20 VMON readings per millisecond. It uses one mean.
- `sim/tb/tb12_power.py:92–93,133–134` still groups the **15 V**, 0 °C, 100–300 ms fall `p15_slow` with ports supplying only 5/4.75 V. The resulting row at `sim/REPORT.md:857` assigns the 103 mV maximum to the wrong population. The 80 mV abrupt versus 103 mV slow distinction is now present elsewhere. The restart peaks are correctly separated in `review/RESOLUTION.md:44` and `sim/REPORT.md:1580,1808`, 3.925 A for tb20 and 3.642 A for tb21.

**Effect and smallest correction.** Parts quotations, timing acceptance and regression expectations depend on which summary is read. Split the 15 V slow row, update the source text and derive common figures from the same tables before generating the report again.

## Disposition of the fifth review

“Closed” here concerns the specific issue raised in review 5. It conveys no shop acceptance or hardware qualification.

| ID | Status | Basis |
|---|---|---|
| T1 | **Not closed** | The larger R607 clears the original overload and B now runs. U1 defeats the peak inference on a different, automatically selected bank. U4 contradicts the operating table. |
| T2 | **Not closed** | The extension exceeds the duration test and exposes a sustained DUT overvoltage. The two responses help assess reverse charge but cannot establish safe recovery. U2. |
| T3 | Closed | Both paths now use the same validity result. The old synthetic rows time out at 50 ms, short rows use the fixed denominator and chunk boundaries agree. |
| T4 | **Not closed** | Better clock routing and seven delayed hops. SDO4 final settling, extraction and timing assumptions remain open. U3 and U5. |
| T5 | Closed | Both order documents now require fill and cap or written acceptance with first-board X-ray for the nine U1101 vias. Execution still requires the fab. U6 is a different, newly introduced hole. |
| T6 | Closed | All four front holes have at least 4.1237 mm to copper on both outer faces. |
| T7 | **Not closed** | The six pad locations and parts are corrected. The compression statement still disagrees with both bank seats. U8. |
| T8 | Closed | Both enlarged USB windows admit the stated sharp gauge with 0.284 mm nominal clearance. Cutter notes agree. U7 concerns the header windows. |
| T9 | Closed | `DESIGN.md:224–230` explicitly permits the fixture current until removal, separates the held-range calibration samples after 5 ms and invalidates ordinary samples until 50 µs after restart. |
| T10 | **Not closed** | Both larger peaks are reported, but the 15 V slow-fall row still has a 5/4.75 V-only label. U9. |

### Hard requirements since review 5

**No overall status changed** against the hard-requirement table in `ASTRA_REVIEW_5.md`. The evidence changed in the following areas.

| Requirement | Status and change in evidence |
|---|---|
| ESR on channels 1 and 2 | **Not met.** Both 12-step banks and bypasses are present. A's continuous rating problem is resolved. U1 violates the agreed overload shutdown behavior and U4 interrupts a listed load. |
| 0.8–5 V inline operation and survival of reverse current | Needs hardware. The stepped-input risk now includes exposure of the DUT for milliseconds. The tested backup detector limited reverse charge. |
| Simultaneous ≥100 ksps | Needs hardware. Frame order and gross schedule pass. U3 and U5 limit confidence in bit integrity and skew. |
| Connector access and millable 6061-T6 case | Met at nominal geometry. USB access and front isolation improved. U7 limits mating tolerance. |
| Electronics under $80 per device | Met at the saved prices including U1101. $73.9587 leaves $6.0413 before bare board, assembly and case costs. |

## What I verified myself

### Exact A and B replay and validity tests

I ran ngspice 45.2 on a scratch copy using the project's `bench.chan`, with `QPP_PROJECT` pointing to the copied schematic and `sim/models` at the original relative path. Both old stimuli used the original G7-only state regardless of today's picker. The source was initialized at 5 V with OUT enabled, BCOMP = 0, LOCK = 12 V and clocks running. The load capacitor was 10 µF **in series with 2 Ω**. I used the R801/C802/XU803 acquisition fragment from `sim/tb/tb17_restart.py:27` and the following for A. For B I changed 2000u to 2004.5u and 0.88 to 0.66.

```spice
VCX cx 0 PULSE(0 1 2000u 0.1u 0.1u 5u 10u)
BPX out 0 I=V(cx)*0.88*0.5*(1+tanh((V(out)-0.2)*30))+V(out)*1e-6
VCNV cnv 0 PULSE(0 3.3 0 5n 5n 9.2u 10u)
```

I integrated `(V(vs) − V(net__q608_d))² / 6.2` over 5–10 ms of 10.01 ms, passed `v(net__u803_in)` to `fw.ticks` in place of INA at `t0=10e-6-5e-9`, kept the 62.5 µV rounding and used `(x−VOFS)/GAIN/reff(r)×0.98049`. I ran `fw.decide(fw.Source(5,(7,),False), rows, hold=20, loop=5)`. Using the calibrated 0.05644791 Ω path gave the same decisions. Each settled window had 500 valid frames.

| Original load | R607 at 50 ns / 20 ns max step | Share of new 2 W rating | Rule 12 estimate | Minimum VOUT | Digital replay |
|---|---:|---:|---:|---:|---|
| A, 0.88 A at CNV | 1.316218 / 1.316215 W | 65.81% | 2.24223 W | 1.468 V | Off at 2.34101 s, branch power |
| B, 0.66 A at +4.5 µs | 0.740317 / 0.740316 W | 37.02% | 1.68774 W | 2.350 V | Still on after 20 s |

I used trapezoidal integration at relative tolerance 0.001. At 20 ns and 0.0003 the direct runs stopped at VIS during initialization. Adding `chgtol=1e-13` and a `vntol=2e-5` option before the deck's existing `vntol=1e-5` gave the second value in each power pair. Only completed transients were scored. The 63% and 36% in tb20 use 50 ns edges and a 4.95 µs plateau, versus 100 ns edges and a 5 µs plateau here, 50% versus 51% effective duty. That bench also stops range clocks after 3 ms, omits the clocked ADC fragment and ends at 8.5 ms. A's shutdown is conservative in the forced single-branch state. The actual rule 11 operating-table counterexample is U4.

For U4 I repeated both simulations with the 2 µs maximum step Gear runs replaced by 100 ns maximum steps, trapezoidal integration, relative tolerance 0.001 and `chgtol=1e-13`. Both trip ticks were unchanged. An intermediate tighter Gear attempt stopped before 1 µs. The U1 fixed-peak replay also stopped the second overload at 0.869 s.

**T3.** For `Source(5,(11,),False,path=0.057)` I supplied VMON 0.75 V, 20 mA, ADC 0.252 V, no FLT_N fault. All 100 tags 0000 with EVT set, 100 alternating 1000/0000 with EVT clear, and 90 alternating tags all yielded zero good frames and `no measurement` on tick 50. With 49 valid slots I got the same trip. With 50 or 100 valid slots there was no trip in 60 ticks. In a separate 6,011-frame stream a flag at index 100 suppressed 99–105. A change to range 4 at 199 through 221 suppressed 198/199 and 221/222. I included two more boundary flags and a full-scale code. For chunk sizes 1, 2, 3, 7, 49, 100 and 160, `Mask.push` agreed on all 6,010 decidable frames with the whole-stream mask. The final frame awaits its successor.

### Independent timing check

**Topology and polarities.** I traced the pins in the board and schematic and compared the reviewed netlists across commits. Joining the two ends of each of the seven new data resistors left 59 of 62 nets touching these ADCs, shift registers and U1104 identical. Only SCK, CNV and ground had changed pin sets. U803.9 is grounded. Pin 7 of each ADC drives pin 9 of the next through R832, R833, R834. U810.7 drives U802.10. On U802 → U804 → U813 → U909 → U910, pin 9 is true QH, 10 is SER, 15 is low, 1 is CNV and 2 is SCK. Parallel output order is pins 6, 5, 4, 3, 14, 13, 12, 11. The four inter-register links use R835, R836, R837, R966. U910.9 → R965 → U1104.2 → U1104.4 → U1101.4 is noninverting. For example D1_3 goes through RN901 to U902.8 (−) with VTH1 at .9 (+), then .14 to U909.14. The logic group stays inverted.

| Bits in wire order, first bit numbered 0 | Receiver interpretation, unchanged |
|---|---|
| 0–15 | U910 then U909, channels 4→1, inverted D3→D0 |
| 16–23 | U813, FLT_N 4→1 active low, then EVT 4→1 active high |
| 24–39 | U804 then U802, channels 4→1, R5_N→R2_N |
| 40–103 | U810, U809, U807, U803, each 16 bits MSB first |

Mode 0 samples the old QH on the rising edge while the registers shift. The ADCs change on the falling edge. With SCK idle low and SDI low at CNV, there is no busy bit. The 40 extra shift clocks flush zeros through the ADC chain after its 64 bits. A 128 MHz clock divided by ten gives 78.125 ns per bit, 8.125 µs per frame, 1.3 MB/s at 100 ksps. A 1 µs lead leaves 875 ns in the 10 µs period. At 9.2 µs CNV high, the conservative end of the 104 cycles is 75 ns before CNV falls. CNV is low for 800 ns. Acquisition has about 9.15 µs after maximum conversion. The 147 ns raw conversion guard must also cover clock/CNV delay differences and first-bit setup. The measured model delays below leave ample space for that first bit.

**Limits used.**

- [TPC5161, pp. 8–9 and 16–17](https://static.3peak.com/res/doc/ds/Datasheet_TPC5161.pdf), 20 pF test load. Conversion ≤853 ns, acquisition ≥813 ns, period ≥25 ns, SCK high/low ≥5 ns. Falling-edge output hold 3.5 ns, valid by 23 ns. The 15 ns row requires VIO above 3.3 V. SDI setup/hold at falling SCK 0/0.5 ns. SDI and SCK setup at CNV 8 ns, holds 0 and 0.5 ns.
- [SN74LV165A, sections 6.3, 6.7, 6.10 and Fig. 7-1](https://www.ti.com/lit/ds/symlink/sn74lv165a.pdf), 3.3 ±0.3 V. CLK high/low ≥7 ns, load low ≥9 ns, load high before CLK ≥6 ns. Parallel setup/hold 8.5/0.5 ns, SER 6/0 ns, CLK to QH 1–18 ns at 15 pF. Input transition limit 100 ns/V. The timing fixture uses much faster edges than some routed signals.
- [74LVC244APW, tables 4, 7 and 9](https://pcbparts.dev/mcp/datasheet/C6079) and [74LVC1G17W5-7, switching characteristics](https://pcbparts.dev/mcp/datasheet/C151394). At 3.0–3.6 V through 85 °C use 1.5–5.9 ns and 0.7–5.5 ns respectively at 50 pF. The latter is 0.7–4.6 ns at 15 pF. The project's 1 ns minimum for U1104 alone is optimistic, its 1 ns for U1103 conservative. The two minima sum to 2.2 ns.
- [Nordic P2 high-drive SPIM timing](https://docs.nordicsemi.com/r/bundle/ps_nrf54lm20a/page/elspec.html-unique_648736135) gives SDI setup/hold 34/0 ns. [IFTIMING.RXDELAY](https://docs.nordicsemi.com/r/bundle/ps_nrf54lm20a/page/spim.html-register.iftiming.rxdelay) resets to 2 and counts SPIM core cycles from the sampling edge. With [SPIM00](https://docs.nordicsemi.com/r/bundle/ps_nrf54lm20a/page/spim.html-topic) at 128 MHz, setting 3 changes the sampling time by +7.8125 ns. My budget assumes the published external timing applies at reset and gives credit for only that increment. Confirm this reference and the selected high drive with a known pattern.

**Edge tests.** I regenerated the line description in scratch and compared it with the released JSON. I ran the 27 clock and 48 data LC cases with independent scoring over four 78.125 ns clock periods and two alternating data cycles, 50 ps maximum step. I used the full 12.8 MHz repetition as an edge stress on CNV and RCLK, a much faster repetition than their actual rates. I used equal intervals between rising and falling launches. In tb22 the fast data stimulus uses a 1 ns rise plus a 57 ns plateau for a nominal 60 ns interval. Measuring from 60 ns gives a 2 ns head start to the falling edge and understates hold. I used the first departure and final valid level on both polarities. A second set of 75 cases used finer fill sampling and single via transitions as in U5. These are sensitivity runs on the same underlying LC assumptions.

Maximum 30–70% transition times in ns on the released network, rounded to 0.01 ns, were as follows. All 22 clock inputs had one midpoint crossing per edge. The longest SCK traversal was 9.79 ns. Even using global 3.00–17.57 ns arrival extremes, a half-period leaves over 24 ns high or low at a valid level. Maximum SCK reversal inside the transition was about 32 mV on repeated edges.

| Receiver | ADC_SCK | CNV |
|---|---:|---:|
| U803 | 9.71 | 14.20 |
| U807 | 9.78 | 14.15 |
| U809 | 9.75 | 13.77 |
| U810 | 9.48 | 14.08 |
| U802 | 9.78 | 13.96 |
| U804 | 9.68 | 13.88 |
| U813 | 9.72 | 13.85 |
| U909 | 9.79 | 13.86 |
| U910 | 9.50 | 14.08 |

CNV skew across the four ADCs on the first rising edge was **1.271 ns** at equal midpoints, **6.367 ns** at independently varied 1.35–1.95 V and **15.052 ns** in the wider 0.99–2.31 V stress test. These are deterministic threshold and flight-time effects. At the slowest edge the average slope through the window is 0.093 V/ns, so 10 mV of local threshold noise would correspond to about 0.11 ns at that slope. The ADC lists typical 4 ns aperture delay. Timer jitter, local noise, device aperture spread and actual simultaneous sampling skew remain to measure.

**Per-hop margins.** All values below are ns. Hold = minimum output delay + first data arrival − required hold − late receiver skew. Setup = available period − maximum output delay − last data settling time − required setup − late sender skew. For SDO4 the opposite edges give half a period to setup and another half to hold. I checked adverse clock differences within each simulated clock case. The first pair uses tb22's 1.35–1.95 V band for clock and earliest data, with final data valid at 30/70%. The stress pair widens early/late decisions to 30/70%. Data-sheet logic levels are not specified trip points. Combining their extremes with independent pin timing pessimistically stacks uncertainties. Treat the results as sensitivity calculations. Actual margins depend on device behavior.

| Link | Series Ω | Latest valid data after launch | Hold / setup | Wider stress hold / setup |
|---|---:|---:|---:|---:|
| U803 → U807 | 2200 | 41.57 | 5.11 / 8.19 | −1.38 / 4.07 |
| U807 → U809 | 1500 | 37.21 | 5.84 / 13.29 | −1.71 / 8.64 |
| U809 → U810 | 1500 | 35.19 | 5.54 / 15.91 | −2.20 / 10.87 |
| U810 → U802 | 0 | 14.75 | 39.51 / **−9.41** | 34.56 / −15.00 |
| U802 → U804 | 2200 | 31.24 | 2.85 / 18.38 | −4.47 / 13.33 |
| U804 → U813 | 3900 | 36.89 | 3.56 / 12.43 | −3.77 / 7.02 |
| U813 → U909 | 3300 | 39.21 | 4.85 / 9.70 | −2.76 / 4.53 |
| U909 → U910 | 2200 | 37.47 | 5.31 / 12.24 | −3.44 / 7.31 |
| U910 → U1104 → U1101 | 22 | See below | 0.78 / 7.35 | −1.49 / 3.83 |

The seven data inputs with series resistors took at most 27.80 ns through 30–70%, about 21.1 ns/V averaged across that window. The U910 return calculation uses 5.394–14.036 ns to U910 CLK after U1103 switches. With tb22's 1.148 ns RC allowance for late data and no credit for early line delay, setup = 78.125 − 5.9 − 14.036 − 18 − 1.148 − 5.5 − 34 + 7.8125 = 7.354 ns. Hold = 1.5 + 5.394 + 1 + 0.7 − 7.8125 = 0.782 ns. With RXDELAY at reset, setup would be about −0.46 ns on this calculation. Individual data-sheet times apply at stated fixture loads and thresholds. A line model driven by a ramp can include part of the same delay.

I separately screened the paths omitted from the distributed clock model. MCU to U1103 SCK/CNV/RCLK copper lengths were 29.24/10.65/8.60 mm. U910 to U1104 through R965 was 14.57 mm and U1104 to P2.04 was 8.34 mm. In short LC ladders at 71/126 Ω, 6.13 ps/mm, 1 nH/0.5 pF per via, 20 Ω/1 ns or 60 Ω/3 ns sources and 4/8 pF inputs, all five had one midpoint crossing. Maximum midpoint delays were 0.78/0.63/0.55/0.76/0.61 ns respectively. These illustrative loads and the Schmitt input's actual switching levels merit checking against the narrow MCU margin.

**Range registers.** RCLK transition maxima at U201/U301/U401/U501 pin 11 were 10.05/9.92/9.82/9.98 ns. The [fitted LX SN74HC194DR tables, pp. 9–10](https://pcbparts.dev/mcp/datasheet/C22449651) have no exact 3.3 V row. Even the slower 2 V entries through 85 °C give 4.8 MHz minimum maximum frequency, 100 ns pulse and select setup, 0 ns select hold, 60 ns reset removal and 155 ns CP to Q maximum. RCLK is 200 kHz, with about 2.45 µs high. A scheduled shift is 200 ns after CNV, the preceding one 4.8 µs before. The DNSTB edge at +4.5 µs every other frame leaves 700 ns before the next rising RCLK. This supports the synchronous schedule and parallel capture. Asynchronous comparator selects and reset release can still coincide with a clock. Check invalid-tag rejection on hardware.

**Driver loading to measure.** The `71_126` fast SCK model draws 96.3 mA peak from U1103.14, over 50 mA for 2.93 ns, versus 52.0 mA for 0.43 ns above that level at the slow corner. CNV and RCLK fast peaks were about 56 mA. Table 4 of the [244 data sheet](https://pcbparts.dev/mcp/datasheet/C6079) gives ±50 mA output current. These are transient currents in idealized models of voltage sources with series resistance charging roughly 100 pF plus the network. They do not establish actual device stress or validate applying a 50 pF delay bound. Check transient drive, simultaneous switching and rail bounce with a realistic driver model and on the first board. Modeled R1105 average at continuous 12.8 MHz was about 13.5 mW.

### Board, released copper and assembly

- I worked from a commit archive under `/tmp`, reviewing the 112-file diff outside `sim/out` and `sim/netlists` and selecting generated evidence separately. I used the supplied KiCad CLI 10.99.0-bp.17.4 in the copy. ERC and DRC with all configured severities, `--schematic-parity --all-track-errors` and the existing saved fills gave zero violations, parity differences and unconnected items. Project ignores still apply, including the ERC simulation-model check. I used no editor or IPC server, made no design changes and generated no replacement manufacturing files.
- I checked the schematic netlist against `plan/netlist_reviewed.txt` and parsed the board pads independently. All 3,385 schematic pin identities matched after normalizing the escaped slash in net names. There were 711 multidrop nets with 3,318 pins, 67 singleton nets and 44 additional test-point pins. I found no global labels.
- I verified all 22 entries in `mfg/quad_power_profiler/SHA256SUMS`. I reconstructed the four positive copper layers from flashed apertures, stroked tracks and regions, joined intersecting copper within each layer and linked the layers at plated drill centers. I then tested the pad coordinates against the schematic net assignments independently of the Gerber net labels. **778 nets, 778 connected pad groups, zero missing, open or shorted nets.** The front X2 attributes also matched 3,599 distinct named pad locations. Three further marks were fiducials. Geometry uses polygonal approximations to curved apertures. This checks connectivity and leaves production CAM tolerances to the fab.
- Drill locations matched 2,723 vias, 83 other plated holes/slots and 8 nonplated holes. Minimum track was 0.15 mm. The Ø0.30 via drills split into 970 Ø0.50 lands and 1,753 Ø0.60 lands, minimum nominal annulus 0.10 mm. At H1–H4 (x 83.52, 140.72, 197.92, 255.12, y 148) each outer copper clearance was 4.12375 mm from center, about 0.924 mm beyond the 3.2 mm hardware envelope. Inner copper comes to 1.8505 mm. H5–H7 retain their ground connection.
- I checked 3,553 front paste features and 3,613 front / 94 back mask openings. U1101.53 has nine Ø0.30 vias at x 215.415/216.600/217.785 and y 39.415/40.600/41.785. All open at the front and are covered at the back. Its 16 paste windows occupy 13.661 mm² of the 4.7 mm square pad, about 62%, with 0.104 mm minimum clearance to drill edges. `quad_power_profiler.fab.json:19–21` and `mfg/ORDER.md` section 1 agree on the process. U6 is the tenth front-mask hit.
- Intersecting track centers with the saved adjacent GND fills gave 146.89 of 185.40 mm for ADC_SCK, 143.38 of 171.16 mm for CNV. Back traces over VSYS account for 11.45 and 8.23 mm respectively. The longest merged back gap away from both fills was 5.024 and 0.991 mm respectively. The U1103.14/.18/.16 output pins are 1.44/1.64/1.44 mm straight-line pad-center distance from R1105/R1119/R1120. The input pads of R832–R837 and R966 are 7.00, 6.30, 4.61, 1.07, 1.43, 2.65 and 1.91 mm from the respective driver pads.

**BOM and placement.** I expanded `bom.csv` by designator, checked quantities, value, footprint, manufacturer, MPN and catalog ID against the schematic and board as applicable, and compared position, angle and side with `positions.csv` using the placement file's inverted Y. All 1,071 parts on 143 lines appeared once and were on top. The remaining 54 board footprints were 44 test points, 7 holes and 3 fiducials. The 12 sockets, four combined 2 × 6 headers, two USB-C connectors, SWD header and customer-supplied MCU are accounted for. Applying the stored price breaks per quantity gave $73.9587, $72.6061, $67.0154, $61.2201 and $49.4344 per unit at 1, 2, 5, 10 and 100 respectively. The stored stock counts cover five units for 142 lines. The U1101 count is zero.

**Changed and uprated parts.** I checked package, ordering codes and nominal ratings from the following public family sheets against the BOM. Power ratings require the applicable thermal conditions.

| Positions on bank 1, repeated on bank 2 | Part checked | Result |
|---|---|---|
| R603 | [PT2512FK-7W0R39L](https://pcbparts.dev/mcp/datasheet/C875887) | 0.39 Ω, 2512, 2 W |
| R604, R605, R639 | [RLH25FEER750](https://pcbparts.dev/mcp/datasheet/C7421578) | 0.75 Ω each, 2512, 2 W. R605 + R639 form 1.5 Ω. |
| R606, R611 | [FRP2512F3R30TS](https://pcbparts.dev/mcp/datasheet/C7468316), [FRP2512F1000TS](https://pcbparts.dev/mcp/datasheet/C5126189) | 3.3 and 100 Ω, 2512, 2 W |
| R607, R609 | [RC2512FK-7W6R2L](https://pcbparts.dev/mcp/datasheet/C7337064), [RC2512FK-7W24RL](https://pcbparts.dev/mcp/datasheet/C6639294) | 6.2 and 24 Ω, 2512, 2 W |
| R608 | [CRH2512F12R0E04Z](https://pcbparts.dev/mcp/datasheet/C175241) | 12 Ω, 2512, 2 W |

C1113–C1115 are [0402CG101J500NT](https://pcbparts.dev/mcp/datasheet/C1546), 0402, 100 pF, C0G, ±5%, 50 V. Each connects the resistor junction to GND. The SCK network uses [22 Ω](https://pcbparts.dev/mcp/datasheet/C25092) then [47 Ω](https://pcbparts.dev/mcp/datasheet/C25118), the other two 47 Ω each side. R1122 is [47 kΩ](https://pcbparts.dev/mcp/datasheet/C25792) to ground. The seven data resistors are [1.5 kΩ](https://pcbparts.dev/mcp/datasheet/C25867), [2.2 kΩ](https://pcbparts.dev/mcp/datasheet/C25879), [3.3 kΩ](https://pcbparts.dev/mcp/datasheet/C25890) or [3.9 kΩ](https://pcbparts.dev/mcp/datasheet/C51721) per the hop table. These 0402 WG parts are rated 1/16 W, 5% for the clock resistors and 1% for the data resistors and R1122.

### Enclosure and shop instructions

I read the released `quad_power_profiler.step`, `mech/enclosure_{shell,base,hardware}.step` and both case fabrication notes. Using FreeCAD's STEP reader I checked solids and section geometry, reran `mech/checks/fit.py` in four shards and repeated the 0.2 mm insertion search. I checked the board slab separately because the fit script skips it.

- The shell and base are each one valid solid, 174.38666 and 119.18726 cm³. Both are 248 × 142.5 mm, heights 25.2 and 3.5 mm. Seven blind Ø2.5 tap bores run from Z 1.6 to 10.6. The notes specify M3 × 0.5, 7 mm thread in 9 mm depth, Ø3.4 clearance and Ø6.8 × 90° countersinks in the plate, with rear seats/countersinks and threads masked for finishing. The front and rear legend orientations are stated. The legend files are unchanged from the later snapshot `30d43fe1` covered in review 5.
- There were 1,129 component solids plus the slab and 35 hardware solids. No hard collision with shell or base was found. The closest shell clearance was 0.30 mm at the socket bodies. The 34 hardware contacts are consistent with soft pads. The fit summary treats volumes ≤0.05 mm³ as contact for components, and 99 mm as a search sentinel. The 0.2 mm section search found a path at 5.25° tilt, 2.4 mm shift and 0.65 mm vertical offset. This simplified search cannot certify pad drag or actual solder tails.
- USB openings at X 119 and 172 are 14 × 8 mm R2.0. The 12.35 × 6.50 mm sharp boxes at Z 3.23 passed both with 0.284 mm corner clearance. Even enlarging each dimension of the gauge by 0.10 mm and offsetting it 0.10 mm in both axes left 0.072 mm. All four header gauges passed at nominal. The specified cutters up to Ø4 mm for USB and Ø3 mm for R1.6 header corners fit. U7 and U8 cover the remaining dimensional issues.

### Simulation record and solver fallback

I counted **31 result tables, 1,991 PASS rows**, 1,315 channel-1/shared and 676 channel-4 checks. Running `sim/make_report.py` in the archive reproduced `sim/REPORT.md` byte for byte. This establishes which results it reports. U1–U5 identify coverage or scoring issues with passing tests.

I reran the two `tb10_settle_{0p0,4p0}.cir` cases behind `sim/tb/tb10_acquisition.py:34–55`. Removing the 1 TΩ shunt caused an initial-time-step failure at Q804's BSS138 model. For each delay, 0 and 4 µs, I swept `rshunt` over 10¹¹, 10¹² and 10¹³ Ω with Gear integration. All six reached 650 µs. At the 55 sampling instants and the final 20 reference readings I found these ranges.

| Metric | Range, LSB | Limit, LSB |
|---|---:|---:|
| Switched U803 input error | 0.001628–0.001757 | 0.5 |
| Quiet U807 at 3.9 V | 0.06397–0.06418 | 1 |
| Reference change | 0.023401–0.023407 | 0.5 |

A global shunt can hide a floating node or affect a leakage experiment. At 5 V this one adds 5 pA per node. Here the signal paths include 100 Ω input resistors and the bus has 4.7 kΩ pulls. The two-decade sweep changed the quiet result by about 0.00021 LSB. **I found no evidence that the fallback conceals a settling failure.** Keep it local to this bench and record when it is selected.

### Evidence read only and measurements still needed

I used the archived results for the rest of the suite. I did not rerun all 31 campaigns, characterize silicon or reproduce the unchanged analog, thermal, USB and power-distribution reviews. Prices, stock, assembly minimums and material/finish commitments are those in the files. I did not verify live allocation, inspect real solder joints, qualify the actual milling process or establish a lead-inductance limit on hardware.

For a corrected first article, start with an independently limited fixture. Measure bank energy through cutoff, VOUT and reverse charge through full recovery, SDO4 at U802 with its local clock, CNV skew, the range tags and all 104 bits with a known pattern under sustained USB load. Inspect both via locations and check gauge fit, pad impressions, front isolation and rear bonding after finish. These measurements remain separate from the release findings above.
