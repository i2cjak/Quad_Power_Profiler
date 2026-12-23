# Quad power profiler: design description

A 4-channel precision power profiler and programmable source/ammeter. This document covers the circuit, the board and the case.

- Schematic: `boards/quad_power_profiler/quad_power_profiler.kicad_pro` (KiCad 10.99, the development version; KiCad 10 cannot open the files. 12 sheets, 1084 parts and 7 mounting holes)
- Board: `boards/quad_power_profiler/quad_power_profiler.kicad_pcb`, 238 × 135 mm, 4 layers; checks: `review/PCB_CHECKS.md`
- Case: `mech/ENCLOSURE.md`
- What to order: `mfg/ORDER.md`
- Simulation results: `sim/REPORT.md`
- Parts list with prices: `mfg/bom/BOM.md`
- Independent reviews: `review/ASTRA_REVIEW.md`, `review/ASTRA_REVIEW_2.md`, `review/ASTRA_REVIEW_3.md`, `review/ASTRA_REVIEW_4.md`, `review/ASTRA_REVIEW_4_CLOSING.md`, `review/ASTRA_REVIEW_5.md`, `review/ASTRA_REVIEW_6.md`, `review/ASTRA_REVIEW_7.md`, `review/ASTRA_REVIEW_8.md`, `review/ASTRA_REVIEW_9.md`, `review/ASTRA_REVIEW_10.md`; what became of each finding: `review/RESOLUTION.md`

All performance figures below come from simulation or data sheets. Nothing has been measured on hardware.

## Targets and results

| Target | Result | Shown by |
|---|---|---|
| Parts under $80 for 4 channels | $76.40 for one unit, $63.66 each for 10, $51.17 each for 100. The bare board, assembly and case come on top | `mfg/bom/BOM.md` |
| 4 identical channels, 5 ranges, 200 nA to 1 A | 1 kΩ, 82 Ω, 6.8 Ω, 0.56 Ω and 50 mΩ shunts; range changes in hardware. After a load step of two to six decades the reading is within 5 % of the true current after 1.7 to 100 µs, depending on the step and on the capacitor at the load | tb02, tb03 |
| Survive 1.2 A peak | Current limit at 1.24 to 1.38 A over part tolerances; a lasting overload is switched off in hardware | tb07, tb14, tb16 |
| ≤100–200 nA resolution in the lowest range | 1.2 nA per converter step, 4.2 nA rms noise per sample | tb01 |
| Accuracy ≤10–20 % below 1 µA, ≤1–5 % above | After calibration 2.92 % at 200 nA and 0.577 % at 1 µA; after a further 10 K change 17.1 % at 200 nA, 3.4 % at 1 µA, at most 1 % from 10 µA up (99 % of 3,000 simulated units). Warm-up under load is more than 10 K, see "Limits to know" | tb14, tb26 |
| ≥100 kSPS, all channels at the same time | 100 kSPS, 16 bit, one common conversion pulse | tb10 |
| Source mode 0.8 to 5.0 V, 1 A | Yes, 12-bit setting, burden compensation can be switched on | tb05, tb11 |
| Ammeter mode 0.8 to 5.0 V | Yes, total drop at 1 A 65 to 71 mV on channels 3 and 4, 69 to 76 mV on channels 1 and 2 (the bypass switch of the bank), plus 13.5 mV in the copper of the board | tb06, tb27 |
| Reverse current on all channels | Off or unpowered: blocked. On: cut off within about a microsecond on both sides; nothing more reaches the supply at VIN | tb08 |
| Battery resistance emulation | Channels 1 and 2, 0.12 to 220 Ω at the terminal on every unit, from 0.08 Ω with compensation, with the range held, stable into 10 to 470 µF | tb09 |
| 4 mm sockets and 2.54 mm headers | VIN, VOUT and GND on both, every channel | connector sheet |
| 4 logic inputs per channel | 16 inputs, threshold at half the channel's output voltage | tb13 |
| USB-HS to the host, separate USB-PD port | Two USB-C connectors, no path from either port to the other | tb12 |

## How it works

```
USB-C power ── PD sink ── soft switch ── VSYS 15 V ─┬─ 6 V buck ── +5VA ─ +3V3A   (analog)
                                                    ├─ 12 V linear regulator ── +12VA   (gate drive, amplifiers)
                                                    └─ 4 x tracking buck, one per channel

tracking buck ── source pair ──┐                                 ┌─ ESR bank (channels 1, 2) ─┐
                               ├─ VREG ── 5 shunt ranges ── VSNS ┤                            ├─ VISO ── output pair ── VOUT
VIN ──────────── ammeter pair ─┘             │                   └─ direct (channels 3, 4) ───┘
                                             └─ amplifier ─ ADC ─┐
logic inputs ─ comparators ─ shift registers ────────────────────┴─ one 104-bit frame every 10 µs ─ nRF54LM20A ─ USB-C data
```

### Channel (one sheet, used four times)

**Source mode.** A buck converter follows the output 0.75 V above it. Two back-to-back FETs then regulate linearly, so the output is quiet (0.24 mV of switching ripple at 5 V and 1 A) and the heat stays below 0.8 W at 1 A. The regulation point is VREG, ahead of the shunts.

**Ammeter mode.** A second back-to-back pair connects VIN to VREG. The same amplifier turns this pair fully on and limits the current. Its setpoint stays a little above the supply voltage that the user states (rule 7), so a VIN that is higher does not reach the load, or only for a few milliseconds (see "Limits to know"). With 5.25 V stated the output peaks at 6.31 V while VIN rises to 9 V within 1 ms, and at 7.00 V within 20 µs. R284 (0.12 Ω) and C247 (220 µF, polymer) sit at VIN from the terminal to ground. They take up the energy of the supply lead when the supply steps, drops out or returns, so that the output stays below 6 V then. R285 (2.2 kΩ) from VIN to ground empties C247 after the supply has been unplugged. It takes 2.3 mA from a 5 V supply, ahead of the shunts and therefore not in the reading.

**Ranges.** The 1 kΩ shunt is always in circuit; four FETs add the others in parallel. Two comparators watch the amplified shunt voltage: above 3.30 V the next larger range switches on, below 0.35 V the channel goes one range down. A third comparator closes all shunts at once when the shunt drop passes 0.2 V, so a step from 1 µA to 1 A does not collapse the output.

| Range | Resistance | Up at | Down at | ADC step |
|---|---|---|---|---|
| 1 | 1 kΩ | 61 µA | – | 1.23 nA |
| 2 | 75.8 Ω | 805 µA | 38.8 µA | 16.3 nA |
| 3 | 6.25 Ω | 9.8 mA | 469 µA | 197 nA |
| 4 | 0.528 Ω | 116 mA | 5.55 mA | 2.3 µA |
| 5 | 48.2 mΩ | (limit 1.32 A) | 59.6 mA | 25.6 µA |

The range of every sample is latched together with the conversion and sent in the same frame. The control bit LOCK holds the channel in range 5; the reverse trip still works then.

**Output pair.** Two more back-to-back FETs sit between everything inside the channel and VOUT. They open when the channel is off, when the instrument has no power and when the overload latch trips. Nothing inside then sees the voltage at the terminal.

**Interlock.** A comparator (U213A) keeps the output pair open while the voltage inside the channel is more than 6 % above the setpoint. Without it, a channel switched from 5 V to 0.8 V gave the next load up to 4.7 V from its own capacitors. A 150 Ω bleeder empties these capacitors whenever the channel is off or sourcing; in ammeter mode it is disconnected. It also keeps the regulator damped when the load draws almost nothing. A restart at 0.8 V after 5 V stays at or below 0.80 V with every load from 10 pF to 470 µF when firmware waits its 10 ms. After only 1 ms the interlock alone holds it to 1.05 V.

**Reverse trip.** Two comparators work together. U214A compares VSNS with VREG directly and acts within 0.6 µs when a stiff source drives the output. Fast changes reach it through C244 and C245, slow ones through R297 and R298; its bias of about 10 µA is too small to lift a supply at VIN that cannot sink current. D214 holds both inputs at most 0.42 V above its supply, inside the absolute limit of 0.5 V. Above 0.2 V the maker does not say what the comparator puts out. With C247 and R284 at VIN the inputs come there only in the worst combinations of lead and tolerances, after a step or an outage of the supply. Both possible answers were simulated, also with a change from one to the other on the way (tb21). Both are safe: a false trip opens the path for a moment, a missed trip leaves the work to U208D. It acts when VSNS stands 39 to 99 mV above VREG, over voltage, temperature and tolerances. A second one (U208D) watches the current amplifier and catches small currents: when the current runs backwards by more than 1.8 to 2.2 mV across the shunts (at most 45 mA in the largest range), it turns all four range FETs off at once, without a clock or firmware, and also the ammeter pair. U213B keeps the ammeter pair off as long as the inside of the channel is above VIN. An external supply that cannot sink current therefore receives practically nothing.

**Overload latch.** While the current limiter is active it charges a timer. After 7 to 45 ms the output pair opens and stays open until firmware resets it; the pass FETs take at most 42 mJ until then. Two faults do not reach this latch, and firmware ends them:
- a dead short in source mode at 3.3 or 5 V. The pre-regulator collapses at once and the channel retries softly, with about 0.1 W in the pass FETs, for as long as it lasts (rule 9);
- a short behind a single ESR branch, which stays below the current limit (rule 12).

**Event flag.** A reverse trip or a fast range opening can be shorter than 0.1 µs. A small stretcher per channel (two diodes, 220 pF, 330 kΩ and a Schmitt gate) holds the flag for 11 to 107 µs (47 µs typical), so at least one frame shows it. EVT is high when something happened.

**Start-up hold.** Without it the output overshot to 6.8 V at a 5 V setpoint, because the error amplifier had wound up before the pre-regulator was running. A comparator (part of U212, supplied from +12VA) compares the pre-regulator with the output. Until there is 0.2 V to work with, it holds the setpoint and the pass gate at zero. The same circuit restarts a channel softly after a dead short in source mode.

### Battery resistance (channels 1 and 2)

Twelve resistors from 0.1 to 220 Ω, each with its own FET, sit between the shunts and the output pair; firmware enables a combination. A thirteenth FET bypasses the bank. The resistance is real, so the droop follows the current without delay and without a control loop that could oscillate. Current is measured ahead of the bank and is not affected.

- **Hold range 5 (LOCK) while a bank is in use.** A setting is only right for one range, because the shunt is in series with the bank. With 150 mΩ set, a pulse of 1 to 100 mA showed 572 mΩ when the range was free and 151 mΩ with the lock. The price is a coarser current reading: 25.6 µA per step. In this state the regulator is least damped with a large capacitor and hardly any load: at least 36.7° of phase margin at 0.8 V, 52.5° from 1.8 V up.
- **The setting is the total resistance at the terminal.** The shunt path and the output pair always add 56 mΩ in range 5, 50 to 65 mΩ over all units. Firmware subtracts the calibrated path of the unit when it picks the branches from their measured values (rule 16), and reports the resistance that results. In the circuit test this report is right within 0.1 %. The bypass switch is not part of the path: it is off while a bank is in use.
- Without compensation the droop is right from the first microseconds. Burden compensation takes 46.5 mΩ off the path, so 10 mΩ remain (3.5 to 18.5 mΩ over all units; calibrated as well), but it follows through a 1 ms filter and suits pulses of several milliseconds. **With a bank it is only for settings that the unit cannot reach without it**, which are all below about 0.123 Ω. Every unit reaches 0.08 Ω with it, a nominal one 0.066 Ω. Above that it has no use and costs heat. A setting whose permitted current would be less than 0.05 A is refused; that happens only below 0.08 Ω at 5 V, on units with a low path.
- On every unit, with a path of 50 to 65 mΩ, there is a setting within 2 % of any wanted value up to 1 Ω, within 4 % up to 10 Ω and within 10.5 % up to 50 Ω. Above 50 Ω there are only a few settings, up to 39 % away. These figures are the steps between the settings, with resistors within their tolerance (1 %, the 47 Ω part 5 %); with nominal branches they are 3.4 %, 9.7 % and 38 %. The instrument shows the resistance that was really set.
- **Heat.** Ratings: 3 W for 0.1 Ω; 2 W for 0.2, 0.39, 0.75, 3.3, 6.2, 12, 24 and 100 Ω; 1 W for 47 Ω; 4 W for 1.5 Ω (two parts); 0.25 W for 220 Ω. The 100 Ω and 220 Ω parts cannot be overloaded at 5 V. Firmware works out an upper bound of the heat in every branch and switches off in time (rule 12). A short behind a small branch ends after 0.05 to 1.0 s, with at most 1.4 J per watt of rating in any branch.
- **Mean load current that may flow without a time limit**, whatever its waveform is. **The figure that counts is the one that the instrument shows for the setting in use**, worked out from the measured branches of the unit. This table is a guide, for nominal branches and every path of 50 to 65 mΩ:

| Set resistance | 3.0 V | 3.7 V | 4.2 V | 5.0 V |
|---|---|---|---|---|
| 0.075 to 0.09 Ω, compensation on | 0.53 A | 0.28 A | 0.15 A | per unit |
| 0.09 to 0.12 Ω, compensation on | 0.65 A | 0.41 A | 0.28 A | 0.13 A |
| 0.12 to 0.16 Ω | 1.00 A | 1.00 A | 0.97 A | 0.76 A |
| 0.16 to 0.20 Ω | 1.00 A | 0.77 A | 0.64 A | 0.49 A |
| 0.20 to 0.26 Ω | 0.71 A | 0.53 A | 0.44 A | 0.33 A |
| 0.26 to 0.32 Ω | 0.97 A | 0.76 A | 0.64 A | 0.51 A |
| 0.32 to 0.36 Ω | 0.82 A | 0.64 A | 0.54 A | 0.43 A |
| 0.36 to 0.45 Ω | 0.65 A | 0.50 A | 0.42 A | 0.33 A |
| 0.45 to 0.50 Ω | 1.00 A | 0.86 A | 0.74 A | 0.60 A |
| 0.50 to 0.60 Ω | 0.86 A | 0.68 A | 0.59 A | 0.48 A |
| 0.60 to 0.70 Ω | 0.72 A | 0.57 A | 0.49 A | 0.40 A |
| 0.70 to 0.83 Ω | 0.60 A | 0.47 A | 0.41 A | 0.33 A |
| 0.83 to 1.5 Ω | 1.00 A | 1.00 A | 0.90 A | 0.75 A |
| 1.5 to 2 Ω | 1.00 A | 0.84 A | 0.74 A | 0.62 A |
| 2 to 2.5 Ω | 0.83 A | 0.67 A | 0.59 A | 0.49 A |
| 2.5 to 3.2 Ω | 0.66 A | 0.53 A | 0.47 A | 0.39 A |
| 3.2 to 4 Ω | 0.70 A | 0.77 A | 0.68 A | 0.57 A |
| 4 to 5 Ω | 0.55 A | 0.61 A | 0.54 A | 0.45 A |
| 5 to 6.2 Ω | 0.44 A | 0.50 A | 0.44 A | 0.37 A |
| 6.2 to 7 Ω | 0.40 A | 0.49 A | 0.56 A | 0.64 A |
| 7 to 10 Ω | 0.27 A | 0.33 A | 0.38 A | 0.42 A |

  A real unit can pick other branches near the border of a row and then allow less: of 4032 settings of 24 units 0.5 % did. The worst kind of case is 0.832 Ω at 5 V, 0.34 A instead of 0.75 A. "Per unit": no single figure holds there. A unit with a path of 50 mΩ refuses 0.075 Ω at 5 V, one with 56.5 mΩ allows 0.10 A and one with 65 mΩ 0.23 A. Every figure is the lowest one in its row; many settings inside a row allow more. The host shows the limit of the branch set that is really in use (`permitted()` in `sim/fw_rules.py`). From 15 Ω up the resistance itself is the limit. Higher currents are allowed for a time; the energy counters of rule 12 decide how long.

  The limits are lower than the resistors need for a steady current: 0.75 Ω at 5 V would carry a truly steady 1 A. The instrument cannot tell a steady load from one that switches in step with its samples, or from pulses too short for its amplifier, so it always counts with the highest voltage that the setpoint can put across the bank. The figures are rounded down. They hold with 30 mV of error between setpoint and voltage monitor together (rule 16) in the unlucky direction and with branches 1 % above their value, with 2 % to spare; tb20 checks this table for every resistance in steps of 1 mΩ and for units with a path of 50 to 65 mΩ, each with the branches that it picks itself, and the figure that the instrument shows for 24 units with resistors of their own.

### Conversion and data

Four TPC5161 converters share one conversion pulse and one serial line. Range bits, flags and logic inputs are latched by the same pulse. One frame holds, in this order:

| Bits | Content |
|---|---|
| 16 | logic inputs, channel 4 to 1, D3 to D0, inverted |
| 8 | FLT_N of channels 4 to 1 (low = limiting or shut off), then EVT of channels 4 to 1 (high = event) |
| 16 | range bits, channel 4 to 1, R5_N to R2_N |
| 64 | converters 4, 3, 2, 1, most significant bit first |

That is 104 bits every 10 µs, 1.3 MB/s, far below what USB High-Speed carries. The range clock comes from the same timer. A buffer (U1104) on the MCU's own supply drives the data line into the MCU, so the analog side can never lift that pin.

**Clocks and serial data.** ADC_SCK, CNV and RCLK run past up to nine chips over as much as 200 mm of branched line. A single resistor at the buffer does not keep such a line quiet: the edge turned back by up to 0.48 V between the input thresholds, and one edge could count as two. Each of the three now starts with a resistor, 100 pF and 47 Ω at the buffer. The edges take up to 14 ns and turn back by at most 52 mV at any input. Slow edges have a price: two chips with slightly different thresholds see the same edge up to 5.5 ns apart, longer than the shift registers and converters hold their data. A resistor of 1.5 to 3.9 kΩ in seven hops of the data chain (R832 to R837, R966) therefore delays every bit by 6.9 ns or more. Two more transfers are tight. The bit of the last converter has only half a clock to reach the first register, over the longest line (SDO4); R838, 47 Ω at the driver, keeps that line from ringing. The way into the MCU depends on its sampling delay (rule 13).

What is left depends on how far the input thresholds of single chips and pins lie apart, for the clock and for the data. The makers only state that 0.99 V is low and 2.31 V is high. Calculated on the lines of the finished board, with every other figure at its data-sheet limit (tb22):

| Thresholds of single pins, clock and data | Least hold time left | Least set-up time left |
|---|---|---|
| 1.35 to 1.95 V, assumed for real chips | 0.66 ns (into the MCU; 3.9 ns in the chain) | 2.1 ns (SDO4) |
| 1.15 to 2.15 V | −0.5 ns (U802 to U804) | −1.7 ns (SDO4) |
| 0.99 to 2.31 V, all that is allowed | −3.6 ns (U804 to U813) | −3.9 ns (SDO4) |

**The timing is therefore not guaranteed on paper.** It holds for chips whose thresholds lie near the middle, as they typically do, and the pattern test of rule 13 has to show it on every unit, cold and warm.

The amplifier bandwidth is about 92 kHz. Signals above 50 kHz therefore fold back into the reading; there is no steep anti-alias filter.

With no capacitor at the load, 22 nF inside the channel keep the ranges from chattering. They act like extra decoupling in the device under test: in the lowest range the current reading then has a bandwidth of about 7 kHz.

### Microcontroller

**The nRF54LM20A exists in one QFN only: 52 pins, 6 × 6 mm, order code NRF54LM20A-QGAA-R7.** There is no QFN76 or QFN48. The radio is not used: ANT is open, and DECRF stays connected to DECA through its filter as Nordic's reference circuit shows. USB-HS runs from the data port through the ESD array directly to the MCU.

| Function | Pin | Function | Pin |
|---|---|---|---|
| Frame clock | P2.01 | Conversion CNV | P1.07 |
| Frame data ADC_MISO | P2.04 | Range clock RCLK | P1.08 |
| Control strobe, data, clock, enable | P1.15, P1.16, P1.18, P1.19 | Downshift strobe DNSTB | P1.09 |
| Control chain return, inverted | P1.24 | Analog supply good (ANA_PG) | P1.21 |
| I2C SCL, SDA (DAC, PD sink) | P1.03, P1.04 | Output voltage monitors 1 to 4 | P1.00, P1.31, P1.30, P1.29 |
| Button | P0.04 | LEDs | P0.08, P0.09 |

All outputs to the analog side pass through U1103, which switches off while any analog rail is missing (U1105 gives its enable a fast edge). The I2C pull-ups are on +3V3A, which rises before the MCU's own rail; D1103 holds SCL and SDA near +3V3 meanwhile. Pull-downs hold both sides low. After a supply dip the outputs stay off until firmware has taken MC_OE low once (Q1101, Q1102), so an old control word can never switch a channel on again.

The return of the 12 V control chain reaches the MCU through a transistor (Q802) that can only pull down, so it reads inverted.

### Power

The PD sink asks for 15 V and 3 A. **The channels need a charger with the 15 V profile**, in practice one of more than 27 W; full output on all four channels needs 45 W. +12VA comes straight from the 15 V input through a linear regulator, so with a 9 V or 5 V charger the MCU and USB run, ANA_PG stays low and the channels stay off. Firmware reads the contract from the PD sink over I2C and limits the channels to what it got. With all four channels at 5 V and 1 A the port carries 2.13 A.

A supervisor watches +12VA, +5VA and +3V3A. Until all three are good, the converters, the control chain and the range clocks are disconnected. Bleeders and three diodes make the rails fall in a safe order after unplugging (D1208 lets +12VA empty into the falling 15 V rail, so its regulator is never driven backwards), and a comparator (U814) discharges the 40 µF of the converter reference as soon as +5VA falls. It has a supply of its own for that moment: D802 and C836, from +12VA or +5VA, whichever is higher. A plain diode cannot do this job: one with a drop low enough leaks several milliamperes when hot, and the reference IC cannot sink current. R830 (4.7 kΩ) covers the leakage of the diode that is fitted. When the plug is pulled, the reference stays within 80 mV of the converters' supply at 0 °C. When the 15 V input sinks slowly, over 0.1 to 0.3 s, it reaches 103 mV. The converters allow 300 mV.

Two diodes feed the MCU from whichever port has power. With a hot diode at its data-sheet limit, 50 µA can flow into a host that is switched off, and an unconnected data port shows 0.5 V.

### Connectors

Per channel: yellow (VIN), red (VOUT) and black (GND) 4 mm sockets, and one 2 × 6 header. Its upper row carries VIN, GND and VOUT on two pins each, its lower row D0 to D3 and twice GND. In source mode the load goes between VOUT and GND.

## Reverse current

| Channel state | What happens |
|---|---|
| Off | **Blocked** by the output pair, about 1 nA |
| Instrument unpowered | **Blocked.** 4.4 µA through the voltage-monitor path; no rail rises above 31 mV, also with all four outputs driven |
| Sourcing a lower voltage | **Cut off, then sunk:** the ranges open within about a microsecond, at most 4.3 mA remain through the 1 kΩ shunt into the channel's own bleeder |
| Ammeter mode | **Cut off on both sides:** the ranges and the ammeter pair open. A supply at VIN that cannot sink current receives less than 0.1 µC, also when the reverse voltage stays. Until firmware restarts the channel (rule 8a), up to 4.2 mA flow from the device under test into the capacitors of the channel; when these are too high for the stated voltage (2.2 V with 0.8 V stated) the interlock opens the output pair, they are emptied, and it begins again |

If a stiff 5 V source hits a channel that is carrying 1 A at a lower voltage, the first microsecond brings a peak of 3.0 A (7.6 A with only 10 mΩ on both sides). It is set by the capacitors and the resistance of the wiring. When the reverse source goes away, the channel is back within 22 µs.

Zero current sits at 0.2 V (code 3200), so small reverse currents are visible: code 1600 is about −2 µA, code 0 about −4 µA. Larger ones are flagged, not measured. To measure a charging current, connect the charger to VIN and the battery to VOUT.

## Rules for the firmware

The hardware relies on these. They come from the simulations, the data sheets and the reviews.

**The control word.** Eight registers form one chain: channel 1, ESR 1 (two), channel 2, ESR 2 (two), channel 3, channel 4. Send 64 bits, the far end first. Bits Q0 to Q7 of a channel register:

| Q0 | Q1 | Q2 | Q3 | Q4 | Q5 | Q6 | Q7 |
|---|---|---|---|---|---|---|---|
| SRC_EN | AMM_EN | BUCK_EN | LOCK | BCOMP | LED source | LED ammeter | OUT_EN |

**Allowed states of a channel.** Anything else is an error in the program; SRC_EN and AMM_EN together are never allowed.

| State | SRC_EN | AMM_EN | BUCK_EN | OUT_EN | DAC |
|---|---|---|---|---|---|
| Off | 0 | 0 | 0 | 0 | 0, or already the next setpoint |
| Source | 1 | 0 | 1 | 1 | setpoint |
| Ammeter, preparing | 1 | 0 | 0 | 0 | 0 |
| Ammeter, starting | 0 | 1 | 0 | 1 | ramp in 10 ms from 0 to the start value (rule 7), then the start value until the check is passed |
| Ammeter, reconnecting (rule 8a) | 0 | 1 | 0 | 0 | the same ramp |
| Ammeter, running | 0 | 1 | 0 | 1 | the start value, all the time |
| Calibration (CAL, rule 16) | 1 | 0 | 1 | 0 | setpoint |

**Power-up**
1. Keep MC_OE and the strobe low from reset. Wait for ANA_PG to stay high for 20 ms, then 200 ms for the reference. Shift a test pattern and then the all-off word through the chain and compare both at CTL_RET, which reads **inverted**. Strobe the all-off word, and only then raise MC_OE.
2. Read the PD contract from the sink (I2C). Keep all channels off without a 15 V contract, and keep the sum of all channels within its current. Drive SCL and SDA as open drain only.
3. If ANA_PG falls, treat all channels as off and all samples as invalid, take MC_OE low and start again from rule 1. Drop the last millisecond of samples before the fall. The hardware keeps the outputs off until MC_OE has been low once.
4. Set the DAC once to its internal 2.048 V reference, gain 2, and store 0 as its power-up value. Run the watchdog with at most 100 ms; its reset leaves MC_OE low, which opens every output.

**Channels**

5. Change states only as whole control words, so that all bits of a channel change with the same strobe.
6. Restart in source mode at another voltage: go to "off", set the DAC, wait at least 10 ms, go to "source". The interlock is the safety net, not the normal way.
7. **Ammeter mode is armed by the user only**, with the leads connected and the supply switched on; the host says so before it arms. **The user also states the highest voltage U that the supply will have**, 0.8 to 5.25 V. That is its voltage **without load**: the user measures it before arming and again after every change of the supply, and the host asks for that.
    - *Start.* "Off" with the DAC at 0 for at least 10 ms (25 ms after sourcing), "preparing" for 1 ms, then AMM_EN with a DAC ramp of 10 ms, in steps of at most 1 %, up to the **start value: 1.06 × U + 0.12 V** at the regulated node (full scale of the DAC is 6.07 V there). **The DAC stays there as long as the channel is on.** With a right supply the regulator is then out of its range and the pass transistors are closed switches; with a VIN that is higher from the start the regulator holds the load near U. That limit does not depend on a decision of the program. **It is a help against a wrong setting, not a guarantee.** When VIN goes up through the start value while the channel is on, the regulator needs up to about a millisecond to leave its end position, and the load follows VIN until then.
    - *Check.* The terminal must reach 0.65 V within 20 ms, otherwise there is no supply: go to "off". If it stands **above 1.021 × U + 0.042 V for 3 ms**, VIN is higher than the user said: go to "off" and say so. Take the mean of the 20 readings of each millisecond for this, and leave out milliseconds that end with the event flag up. This catches a supply that is set too high, and charge that C247 or the supply still has from a higher voltage. When neither is the case and the event flag is down the channel runs. **The check for a voltage that is too high goes on while it runs**: load pulses can hide the voltage for a while, and a supply can be turned up later.
    - *Loss of the supply:* the path opens with the strobe, up to 1 ms after the decision. A supply that comes back inside of that millisecond reaches the load until then.
    - A terminal that already stands above 0.30 V before the start proves nothing about the supply; ask the user to confirm it.
    - *Running.* A terminal below 0.60 V for 3 ms means that the supply is gone: go to "off" and stay there until the user arms the channel again. VIN itself is not measured, so "running" does not prove that a supply is connected. The loss shows when the load and R285 have emptied C247 at VIN and the capacitors at VOUT: after 3 to 4 ms when the supply itself falls to 0 V at 0.2 to 0.5 A, and after the lead has come off, 71 ms with 100 Ω at 5 V, 0.28 s with 1 kΩ at 3.3 V, and 0.14 s with 200 nA and 1 µF at 0.8 V. The readings are right in that time. When a light load stays above the falling VIN (200 nA at 5 V, or with 10 µF), the path opens by itself, and the event flag starts rule 8a after 2 to 3 ms.
    - Decisions have this order: disarm by the user, fault, lost supply, restart, supply too high.
    - **Recommend to the user to disarm the channel before a lead is changed or the supply is switched**, and to wait two seconds after unplugging before the lead goes to a lower voltage. The protection of the load does not depend on the first: with the channel armed, a supply step or a short outage leaves the output below 6 V. The section "Limits to know" has the figures and their condition.
8. Limit the DAC to 5.0 V output in source mode. The hardware would reach 6 V. In ammeter mode the start value of rule 7 may be higher, up to 5.69 V; clear the DAC before leaving that mode.
8a. **After a reverse event in ammeter mode the path stays open** while the voltage inside the channel is above VIN, and with a light load the device under test itself keeps it there. When EVT is high for 1 ms at a stretch, start the channel again: "off" for 10 ms, "preparing" for 1 ms, "reconnecting" with the DAC ramp of rule 7, then OUT_EN on within 1 ms after the ramp, and the same check before it runs. With a load of 1 mA the first attempt succeeds. As long as the device under test holds its terminal above VIN the flag comes back; repeat the sequence, about every 25 ms, and show the state to the user. If the terminal is below 0.60 V as well, there is no supply: go to "off" and stay there.
9. **Protection task.** It runs every millisecond over the 100 frames of that millisecond and 20 readings of VMON, uses only VMON, the frames (code, range pattern, event flag) and FLT_N, and feeds the watchdog as its last action. Watchdog: 80 ms nominal, 100 ms at most with the tolerance of its oscillator. The same task holds rules 7 and 12; `sim/fw_rules.py` is its reference implementation, and tb20 and tb24 run it on the readings of the simulated circuit. In source mode the frames only answer one question: does the converter work. **No voltage and no power is worked out from them**, because a load can run in step with the samples. In source mode switch the channel off and report it when
    - FLT_N has been low for 20 ms in a row. While a load is being charged a low level only means that the current is limited;
    - the regulated voltage is certainly below 75 % of the setpoint, for 50 ms. It is not measured directly. Add to the mean of 4 × VMON the most that can drop on the way: 1.4 A × (bank + path) while a bank is in use, 0.15 V without one;
    - the terminal has been below 5 % of the setpoint for 1 s.

    Do not restart a channel by itself more than once. The hardware does not count the soft retries of a dead short.
10. To reset the overload latch, hold OUT_EN low for 0.5 s.
11. Battery resistance: hold LOCK. Subtract the calibrated path of the unit from the wanted value. Burden compensation together with a bank only for values that all twelve branches and the path cannot reach; subtract the path that compensation leaves then, also from the calibration. Refuse a setting with compensation whose permitted current is below 0.05 A: with the errors of the voltages even an idle load could look like too much heat there. Of all branch sets within 2 % of the wanted value take the one whose hardest-worked branch has the easiest life (`setting()` in `sim/fw_rules.py`), and report the resistance that was really set and its permitted current. Change branches only in the state "off". Set the bypass branch when emulation is off, never together with another branch. The branch registers hold random bits after power-up; OUT_EN is off by hardware until firmware has written the whole chain.
12. **Heat in the battery resistance.** The rule never trusts the current samples for the heat: the amplifier filters them, and a load that switches exactly with CNV can show no current, or any steady one, in every frame while it draws much more. The mean voltage over the bank comes from VMON, which hardware filters before it is sampled. For any waveform between 0 and V, the mean of the square is at most mean × V. So every millisecond:
    - path = the calibrated path of the unit without the bypass switch; with burden compensation the calibrated rest, about 46.5 mΩ less (3.5 to 18.5 mΩ);
    - mean voltage over the bank = (setpoint + 0.03 V − mean of 4 × VMON) × bank / (bank + path), never more than the highest voltage below. Setpoint means its calibrated value. The 0.03 V are the error of VMON and setpoint together after calibration (rule 16);
    - highest voltage over the bank = (setpoint + 0.03 V) × bank / (bank + path), always. **Never assume a lower peak**, neither because the readings are steady nor because the event flag is down: pulses shorter than about 0.15 µs raise no flag, and more than 10 A can flow in them;
    - bound of the power in a branch = mean × highest × share of the branch, from the measured conductances with their switches (rule 16).

    Collect for every branch the energy above 95 % of its rating and switch the output off at 0.4 J per watt of rating. Collect for the whole bank the energy above 4 W and switch off at 30 J. The sums fall again while the load is lighter or the channel is off, but not below zero. When fewer than 50 of the 100 frames of a millisecond count, for 50 ms in a row, switch off as well. The bound is at or above the real power for every load that was tried; a load whose peaks are far below the assumed one is therefore stopped earlier than its real heat would need. The table in the section on the battery resistance shows what remains.

**Readings**

13. SPI mode 0 at 12.8 MHz with **IFTIMING.RXDELAY = 3**, one step more than its reset value. Without it, the set-up time at the MCU is used up in the worst case. Set P2 to the drive strength for which Nordic states a set-up time of 34 ns or less. **Test every unit with known patterns, cold and warm.** A chip that takes its bit too early or too late shows as bits shifted by one place. The test has three parts, and the logic inputs need a channel that is on, because the thresholds of the logic inputs follow the output voltage and are zero while a channel is off:
    1. *Channels off.* The range bits read 1111 and all four converters read codes near 3200.
    2. *Logic inputs, nothing connected to the outputs.* Set all four channels to 3.3 V in the state "source" and wait until the voltage monitors read 3.3 V ± 0.1 V, at least 20 ms; the thresholds are then 1.65 V. Drive the sixteen inputs with 0 and 3.3 V: 0101 and 1010 on every channel, then a different word on each channel (for example 0001, 0010, 0100 and 1000, and their complements), so that every border between two registers sees both changes. The bits arrive **inverted**; compare each frame with the complement of what was driven.
    3. *Converters.* Give the four channels different voltages with LOCK on and a different load on each, so that neighbouring converters send different codes, and compare every reading with its own channel alone.

    First clock at least 1 µs after the rising edge of CNV; keep CNV high until the last bit is read. Place the edges of RCLK (200 kHz) and DNSTB (50 kHz) away from the CNV edge, as in the simulations: RCLK 0.2 µs, DNSTB 4.5 µs after it.
14. A reading counts only if
    - its event flag, the flag of the reading after it and the flags of the five readings before it are clear,
    - its range equals the range of the reading before and the one after it, and the pattern is one of 1111, 1110, 1100, 1000, 0000 (R5_N to R2_N). Check the pattern itself; do not count the low bits,
    - the converter is not at either end.

    The protection task and the host use the same mask. A frame can be judged only when the next one is there, so the task works on frames that are one frame old. Mark the others as invalid instead of guessing. A load step costs up to 9 readings, an event up to 18, because the flag stays high for 11 to 107 µs and the amplifier needs up to 50 µs to settle after it. Without the flag a reading right after a reverse pulse can be completely wrong although its range looks right.
15. A code below 1600 means reverse current (zero is 3200).
16. **Calibrate every unit once.** Five separate steps; the state of the output differs between them:
    1. *Terminal zero*, all five ranges, at 0.8 V and at 5 V, in the state "source" with **OUT_EN high** and nothing connected. This zero contains the leakage at the terminal. Range 1 settles by itself. Ranges 2 to 5 have to be held: draw a current of that range from the output with the fixture, wait until the range bits show it, stop the range clocks, then take the current away. OUT_EN stays high. Wait 5 ms, read, then start the clocks again.
    2. *Gain*, one known current per range at 3.3 V, clocks running. At 1 A read the voltage at the terminal as well, and without load: the difference gives the resistance of the path, on channels 1 and 2 with the bypass switch in it (about 4 mΩ). Only rule 9 without a bank and the display use this one.
    3. *Battery resistance*, channels 1 and 2, at 3.3 V with LOCK on and the **bypass off**. Read the voltage at the 4 mm sockets without load and with a known current, 1 A or as much as drops 1.5 V: each of the twelve branches alone, then branches 1 and 2 together, and these two once more with burden compensation on, after 10 ms. Wait until the reading is stable: ten times the resistance times the capacitance at the terminal, 10 ms for the 100 Ω branch and 25 ms for the 220 Ω branch with 10 µF. Take the current of the fixture, not the reading of the instrument. The drop divided by the current is the resistance. From these 14 readings `calibrate()` in `sim/fw_rules.py` works out the path without the bypass switch, what compensation leaves of it, and the conductance of every branch with its switch. Rules 9, 11 and 12 use these values for a bank, and the permitted current on the display comes from them (`setting()`). tb09 does it in the circuit, on a unit with other resistors.
    4. *Isolated zero*, range 1 only, in the state CAL (OUT_EN low), at 0.8 V and at 5 V. Store both as `ISO_factory`. They serve rule 17 and nothing else. Leave CAL only through "off" for at least 10 ms and a normal start.
    5. *Setpoint and voltage monitor together*, against a meter at the terminal with nothing connected, at 0.8, 1.8, 3.0, 3.7, 4.2 and 5 V. Store a correction for the DAC and one for 4 × VMON, and interpolate between the voltages. Then check at 2.4, 3.3 and 4.6 V: **the error of the setpoint, and the difference between setpoint and 4 × VMON, both have to be below 20 mV.** Rule 12 counts on 30 mV for each of the two; 10 mV are left for temperature and time. A check of the monitor alone is not enough: the 1 % resistors R241 and R245 can move the setpoint by 28 mV at 4.2 V, and with 28 mV more in the monitor the rule would switch off permitted loads.

    **RCLK and DNSTB are common to all four channels.** Stop them only in a coordinated pause: no channel in ammeter mode, and no channel with a load. The one exception is the current of the fixture on the channel being calibrated, from before the clocks stop until it is taken away. The ordinary data stream of all channels is invalid from the last edge before the pause until 50 µs after the restart. The calibration takes its own readings during the pause, after the 5 ms, and only from frames whose range bits show the held range; if they change, repeat the step. Between the two voltages interpolate. Without calibration the zero error can reach 0.16 µA.
17. **Read the isolated zeros of range 1 again when the inside of the case has become warmer or colder.** The MCU's thermometer alone does not show that: with one channel at 5 V and 1 A its amplifiers warm up by 9 K, the MCU by 1.7 K (tb26). A new reading is due when one of these is true:
    - The die temperature of the MCU has moved by 5 K.
    - The mean current of a channel has changed by more than 0.3 A, or the heat in a battery resistance bank by more than 1 W. Then read again after 10, 20 and 45 minutes as well; the case takes about 20 minutes for the first 63 % of a warm-up.

    Enter CAL from "off" and read `ISO_now` at 0.8 V and at 5 V, at once after switching off, before the channel cools down. **The other channels keep their load during this**: their current shifts the ground of the converters and with it the zero of range 1 by up to 8 nA (tb27), and the reading then takes that out as well, until those loads change. The load of the channel itself loses its supply, so firmware must not do this unasked. It marks values below 10 µA as "zero due" and waits for the user.

    The zero in use is `Zfactory + ISO_now − ISO_factory`, for each of the two voltages. Always start from the factory values: adding a new difference to a zero that is already corrected would count the drift twice. Only the amplifiers' part is renewed; a change of the leakage at the terminal stays unseen. In the tolerance analysis (3000 channels, assumed leakage) 200 nA then stay within 19.2 nA after 10 K; without a new reading 99 % of the channels stay within 34.4 nA. These are model figures, not guarantees: the temperatures at the MCU and at the input circuits have to be measured on the first boards.
18. Voltage monitors: VOUT = 4 × reading, logic threshold = 2 × reading.

## Limits to know

- **Hot-plugging a load in ammeter mode:** a load with up to 1000 µF starts normally at 5 V; 2200 µF trips the overload latch.
- **A supply that steps, drops out or returns while a channel is armed in ammeter mode:** the inductance of the supply lead would lift the output above the supply. C247 and R284 at VIN hold it below 1.2 times the supply voltage, 6 V at 5 V. **The condition for this: supply, lead and contacts together have at least 20 mΩ, and 15 mΩ more for every µH of the lead.** Test leads of up to 1.5 mm² have that: both conductors of a 1 m pair are about 1 µH and 23 mΩ, and two plugged contacts and a supply give more than the first 20 mΩ. At exactly this least resistance, with leads of 0.1 to 5 µH, loads of 0.1 to 470 µF, a step from 0 or 0.8 V or an outage of 0.3 ms, 5 V reach at most 5.69 V at the load, and 5.71 V with other outages, steps and load currents around the worst cases (tb23, 834 cases, with C247 20 % off and up to 30 mΩ in series with it). With nominal parts it is 5.36 V. 5.5 V are passed in 44 of the 726 main cases, for up to 0.34 ms. With half that resistance a short lead gives up to 6.12 V, and 5 µH with only 10 mΩ in all 6.8 V. A supply with remote sensing at the socket can have next to no resistance: do not use it like that. A load that does not stand 6 V needs a look at this with its own supply and leads first. Up to 53 A flow through the ammeter pair for about 4 µs if the lead has no inductance, 15 A with 0.5 µH; the FETs allow 120 A pulses. The VIN terminal stays below 7.4 V.
- **A VIN that is higher than the user said, all the time,** gives the load at most the start value of rule 7, and up to 80 mV more for a moment when a load pulse ends: at most 1.05 V instead of 0.8 V, 2.11 V instead of 1.8 V and 3.70 V instead of 3.3 V. This holds from the first moment of a start, also when load pulses hide the voltage from the program (tb24), **as long as VIN stays above the start value**. The channel switches off after three milliseconds in a row whose mean is above the limit, and the strobe takes up to one more: 3 to 5 ms after the voltage shows. An event flag starts the count again. A capacitor at the load without a load current keeps that voltage. A supply that reads less than 1.021 × U + 0.042 V counts as right, for example 0.85 V for a stated 0.8 V. **A VIN that rises through the start value while the channel is on** passes until the regulator takes over, up to about a millisecond later; a capacitor at the load keeps that voltage until the load has emptied it. There are two ways to that. *The supply is turned up:* with 0.8 V stated and there, 1.6 V when it rises by 1 V per millisecond, and 3.3 V for 2 ms when it jumps to 5 V. *A wrong supply with much resistance*, which the load pulls down to about U and which comes back when the load current ends: with 0.8 V stated, 1.2 V behind 0.37 Ω give 1.19 V, 1.8 V behind 0.97 Ω give 1.59 V, and up to 5 V behind 4.2 Ω give 1.94 V; with 3.3 V stated, 5 V behind 1.7 Ω give 4.29 V. So U has to be the highest voltage that the supply can get to, measured without load. **A load that does not stand that voltage must not be connected.**
- **VIN under load is lower than U.** The lead takes its part: a supply of 0.8 V at 1 A through 100 mΩ leaves 0.7 V at the socket and 0.64 V at the load, and the channel then reports "no supply". Set the supply higher by the drop of the lead, **measure it again without load, and state that higher voltage as U**. Never state the voltage under load: the limit of rule 7 would be too low for the supply, and the load must stand the voltage without load.
- **VIN is for a steady supply.** R284 and C247 hang at the VIN socket all the time, also while the channel is off or the instrument has no power, and carry whatever current repeats there. Three rules follow:
    - **Everything that repeats, ripple of the supply and pulses of the load together, may move VIN at the socket by at most 0.15 V peak to peak**, measured there with the load running. C247 then carries at most 77 % of the ripple current that its maker allows at that frequency (2.9 A at 100 kHz, 0.87 A from 1 kHz, only 0.145 A from 120 Hz to 1 kHz), and R284 0.04 W (tb25). Movements slower than ten times in a second may reach 0.8 V.
    - Steps, plugging in and outages one at a time, not more than one in two seconds. **No supply that switches its output again and again**, on purpose or because it retries after a fault: unplug it. Between 1 and 4.8 V at 2 kHz R284 would take 3.8 W, twice its rating, and C247 5.7 A.
    - Pulses of the load up to 1.2 A keep that limit when supply and lead have at most 0.1 Ω together. **A softer supply needs a look at VIN with an oscilloscope first**: with 0.5 Ω, 1.2 A at 990 Hz move VIN by 0.55 V and give C247 210 % of its rating. That is not allowed for continuous use until the temperature of C247 has been measured. Load pulses at 1 kHz and faster are free, also from a supply of 1 Ω: C247 then carries at most 55 % of its rating.
- **C247 is charged when a supply is plugged in:** about 29 A at first, falling within some 40 µs, from a supply of 50 mΩ. R284 turns about 2 mJ into heat then. Its maker gives no pulse curve; from the volume of the resistor film this is an estimated 4 K, to be confirmed on the first boards. A supply that switches off at such a pulse has to be switched on after it is connected, or ramped up. Its leakage, up to about 1 mA by its data sheet, comes from the supply ahead of the shunts and is not in the reading.
- **The VIN socket keeps its voltage for a moment after the lead has come off.** R285 brings it from 5 V to 0.91 V in one second and to 0.17 V in two, with or without power in the instrument. Wait two seconds before the lead goes to a rail of lower voltage: a charged C247 (2.8 mJ at 5 V) would lift that rail for a moment.
- **What the instrument takes from the supply** besides the measured current: up to 0.41 mA for its own circuits and VIN / 2.2 kΩ in R285, 2.3 mA at 5 V. Both are taken ahead of the shunts and are not in the reading.
- **A supply that is turned up or down slowly:** at 1 V per millisecond the output never passes the final supply voltage on the way up. At up to 1 A it lags by up to 77 mV from the VIN socket and by about 130 mV from the far end of a lead with 50 mΩ, and the supply gives up to 1.2 A (0.5 A load, 470 µF at the load, and C247). At 2 V per millisecond the same load reaches the current limit. On the way down C247 returns its charge to the supply, 0.4 mC from 5 to 3.3 V, and the capacitors of the load and of the channel return up to 27 µC through the channel, in pulses of up to 0.9 A and about 1 µs, most of it into C247. A supply that cannot take current follows only as fast as the load empties C247.
- **Dead short in ammeter mode:** up to 33 A flow for about 50 µs, from the supply and from C247, limited only by the wiring. After that the limiter works in pulses of up to 5.8 A, 0.84 A on average, until the latch opens after about 8 ms.
- **Logic inputs** are for 0 to 5 V. They survive 5.5 V. The comparators behind them stand 36 V with or without supply, and the series resistors are 100 kΩ; driving all sixteen lifts no rail.
- **VIN has a clamp diode and no series fuse.** A supply connected backwards is short-circuited by the clamp; the supply must limit its current. C247 is polarized and may be damaged as well.
- **Fast chargers:** if a charger ramps from 5 V to 15 V at the fastest slope USB-PD allows (30 mV/µs), the capacitors draw up to 5.3 A for less than a millisecond (0.75 A with a charger that ramps ten times slower). USB-PD lets a sink have 100 µF at this moment and makes the source charge it; the instrument has 81.5 µF at nominal value. A strict charger may still switch off and retry.
- **Voltage monitor:** its input stays connected to VOUT when the channel is off, so that firmware can see a driven terminal. It takes only the bias current of U210 while the instrument has power: R249 (1 MΩ) is a series resistor, and the divider sits behind the buffer. In an unpowered instrument the current into U210 is 4.4 µA; the maker allows 10 mA there.
- **+12VA** may carry up to 120 mA; a budget from the data-sheet maxima of every part, with gate charge, gives 101 mA. Its regulator (L78M12) is rated for 500 mA and warms by at most 0.62 W. It guarantees 12 V from 14.5 V up and drops out below. **Supported at full load: a 15 V charger within its USB-PD tolerance (14.25 V at least) and a cable of up to 0.25 Ω, both ways.** VSYS is then 13.58 V. Even with a regulator that needs 2.5 V (+12VA 11.06 V) and a supervisor that trips as early as its tolerances allow, 25 mV at the comparator are left, about 0.25 V at the rail. With less than that the supervisor shuts the channels off once and cleanly; they come back when firmware arms them again.
- **Logic inputs have no hysteresis.** Each bit is sampled every 10 µs; a slow or noisy edge near the threshold can give single wrong samples there. Filter in the host.
- **Room temperature:** up to about 33 °C in the hottest permitted use (both battery resistance banks at the limit of rule 12, four channels loaded) and 39 °C with four channels at 5 V and 1 A. The limit comes from LM339DR and LM393DR2G, commercial parts for 0 to 70 °C. LM2901 and LM2903 have the same pins and allow 125 °C, but larger offsets; the protection limits would have to be worked out again for them. Of the other parts checked, none comes closer than 13 K to its limit in a room of 40 °C; the channel converters are the closest, with their losses taken 1.8 times. The top of the case reaches 39 °C with four channels at 5 V and 1 A and just under 50 °C in the hottest use, in a room of 25 °C. All from a heat model (tb26), not measured. The instrument is meant for indoor use.
- **Warm-up moves small readings.** The amplifiers get 17 K warmer with four channels at 5 V and 1 A and 24 K in the hottest use. 200 nA are then off by up to 30 % (17 K) or 49 % (25 K), after a new reading of the zeros (rule 17) by 13 % or 25 %. 1 µA keeps 2.7 % or 5 %, 10 µA to 1 A 1.7 % or 2.5 % (tb14, 99 % of the simulated units). For the best figures at 200 nA let the instrument warm up for 45 minutes with its load and read the zeros again.

## Main choices

| Choice | Instead of | Why |
|---|---|---|
| One tracking buck and linear stage per channel | One shared supply | 15 V to 0.8 V at 1 A would burn 14 W per channel in a linear stage |
| Range logic, reverse trip, interlock and overload latch in hardware | Firmware | They need an answer in microseconds, also when firmware hangs |
| Output pair behind all sense points | Blocking in the pass FETs only | The first version let a driven output feed current through the sense amplifier into +12VA |
| Range lock for battery emulation | Compensating the shunt of each range | The shunt cannot be subtracted before the current is known |
| Voltage limit in the regulator for the whole run | Full gate drive after a check | Load pulses can hide a wrong supply from any check |
| Real resistors for battery emulation | A control loop | Correct from DC to MHz, cannot oscillate into the load's capacitors |
| Four single converters in a chain | One 4-channel converter | Each sits beside its channel, all four sample on the same pulse, and one data line reads everything |
| Shared channel sheet | Four copies | A change in one channel changes all |

## Board

238 × 135 mm, 4 layers, 1.6 mm, 1 oz copper, all parts on the top side. Layers: signals and parts, ground, VSYS and +12VA with ground, signals. The four channel cells are exact copies at a pitch of 57.2 mm, with the sockets and the header of each channel on the front edge and both USB-C ports on the rear edge. What was checked, and how, is in `review/PCB_CHECKS.md`.

- The shunts sit between two compact stars, VREG and VSNS. The sense amplifier and the reverse detector have pickups of their own at the stars.
- The input nets of the sense amplifier are 2.2 to 2.4 mm long. No VIN, clock or switching copper comes within 1 mm of them.
- The converters sample within 1.5 ns of each other when their thresholds are alike, within 6.3 ns when they lie anywhere from 1.35 to 1.95 V. In the data chain the clock then reaches a receiving chip up to 5.5 ns after the sending one; the resistors in the data lines cover that, but not every threshold that the makers allow (see "Clocks and serial data").
- The copper adds 13.5 mV to the drop from VIN to VOUT at 1 A, or 17 mV at 1.25 A (tb27). 1 A on one channel shifts the ground of another channel's converter against the offset reference by up to 0.20 mV, three channels by up to 0.40 mV. In range 1 that is 8 nA. Rule 17 takes it out for as long as the other loads stay the same; pulses on another channel stay visible in range 1.
- H1 to H4 at the front are isolated holes. H5 to H7 at the rear connect ground to the case, so there is one bond to the case at the USB side.
- Test pads: 8 per channel and 12 for the common part.

## Case

Two parts milled from 6061-T6, 248 × 142.5 × 27.7 mm plus feet: a shell with all openings, and a base plate held by seven countersunk screws from below. Bead blasted, dark anodized, legend engraved by laser. Drawings, hardware list, assembly order and fit checks are in `mech/ENCLOSURE.md`.

## To check before production

**Availability** (snapshot of 2026-12-22, see `mfg/bom/BOM.md`)
- **NRF54LM20A-QGAA-R7 showed no stock** at any of the three sources checked. This is the main schedule risk.
- For 100 units the fab's stock is short of two parts: SN74HC194DR (LX), 370 of 400, and the 82 Ω resistor RT0805BRD0782RL, 253 of 400.
- AO3404A is a second-source part (UMW); AOS lists its own as not for new designs. The AON7544 data sheet is no longer on AOS's site, so its data comes from a distributor copy.

**Footprints to compare with a sample or the makers' drawings**
- The 4 mm socket footprint was made for this project from the maker's drawing: two leads 15.7 mm apart, body 12 mm wide and 13 mm high.
- The AON7544 footprint was made for this project from the maker's recommended land pattern (AOS drawing PO-00047, DFN3x3A_8L_EP1_P). The nearest KiCad library footprint has wider gate and source pads that leave only 0.14 mm between them, too little for solder mask; the new one leaves 0.30 mm.
- The push button, the MCU's QFN52 and the clamp diodes are KiCad library footprints that match the package data.

**To measure on the first boards**
- Leakage at the output node. The 200 nA accuracy assumes 0.1 to 10 nA at 5 V, doubling every 10 K. The parts' data sheets give only much looser limits, so this is not guaranteed on paper.
- Overload, reverse current and range changes with real wiring.

**Schematic library:** the CD4053 symbol is a copy of KiCad's own with its switch pins set to "passive". KiCad's version marks them as inputs and outputs, which makes ERC report errors for a switch that carries signals both ways. ERC reports 0 errors and 0 warnings with KiCad's default rules and no exclusions.
