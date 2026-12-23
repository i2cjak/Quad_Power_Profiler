# What to order for one instrument

Nothing has been ordered or uploaded. Prices and stock are from 2026-12-22, for the three newest parts from 2026-12-23.

## 1. Assembled board

| What | File |
|---|---|
| Order options | `boards/quad_power_profiler/quad_power_profiler.fab.json` |
| Gerbers and drills | `mfg/quad_power_profiler/gerbers/` |
| Parts list and placement | `mfg/quad_power_profiler/bom.csv`, `positions.csv` |
| Assembly drawing | `mfg/quad_power_profiler/drawings/quad_power_profiler_assembly_top.pdf` |

4 layers, 238 × 135 × 1.6 mm, green, ENIG, 1 oz, parts on the top side only. The fab makes at least 5 boards and assembles at least 2.

Electronic parts: 1084 pieces on 146 lines, **$76.40 for one unit** ($19.10 per channel), $63.66 each for 10, $51.17 each for 100. Costs line by line are in `mfg/bom/BOM.md`. The fab had 145 lines in stock.

**One part to watch:** the original maker of the AO3404A (37 small FETs per board) marks it "not for new designs". The parts list uses the version from UMW, which the fab has in stock, so this build is not affected. Choose a successor in a later revision.

**Tell the fab about the ground pad of U1101.** Nine 0.30 mm vias lie in it (x 215.415, 216.600, 217.785 and y 39.415, 40.600, 41.785 in the board file). Solder can run into them. Ask for these nine to be filled and capped. If the fab prefers to solder over open vias, get that in writing and have the first board X-rayed there. The order options cannot carry this request, it goes into the remarks.

**Check the polarity of C247, C347, C447 and C547 in the placement preview.** These four capacitors are polarized. Plus is the pad nearest the front sockets, marked with + on the board. Placed the other way round they fail when a supply is connected.

**The MCU has to be bought elsewhere:** 1× Nordic NRF54LM20A-QGAA-R7 (QFN52) per board, U1101. No source checked had stock. The board cannot be finished without it. Do not substitute.

## 2. Case, two milled parts

| Part | Files |
|---|---|
| Shell, 6061-T6 | `mech/enclosure_shell.fab.json`, `enclosure_shell.step`, `enclosure_legend_top.dxf`, `_front.dxf`, `_rear.dxf` |
| Base plate, 6061-T6 | `mech/enclosure_base.fab.json`, `enclosure_base.step`, `enclosure_legend_bottom.dxf` |

Bead blasted, type II anodized dark charcoal, legend engraved by laser after anodizing. Masked areas, threads and tolerances are in the notes of the `.fab.json` files. No price is known before a shop quotes it.

## 3. Case hardware

This does not count in the electronics budget. The same list with sources is in `mech/hardware.csv`.

| Qty | Part | Maker's number | Price |
|---:|---|---|---|
| 7 | Standoff M3, 6 mm, stud and thread | Würth Elektronik 971060321 | $0.33 each |
| 7 | Countersunk screw M3 × 6, ISO 10642, A2 black | Accu SSK-M3-6-A2-BL | not checked |
| 4 | Rubber foot 12.7 × 3.5 mm | 3M SJ-5012 (BLACK) | CAD 0.197 each, sold from 56 |
| 11 | Light pipe 3 mm | Dialight 515-1301-0500F | CAD 0.871 each at 10 |
| 1 | Gap pad sheet 100 × 100 × 1.5 mm | t-Global TG-A3500F-100-100-1.5 | $9.55 |
| up to 2 | *Only if R601 or R701 stands high:* gap pad 3.9 × 8 × 1.0 mm, 3 W/mK, cut from any small sheet | t-Global TG-A3500F 1.0 mm or similar | not checked |

Assembly order: `mech/ENCLOSURE.md`.

## 4. Before the first power-up

1. Try the 4 mm plugs, the header cables and the USB-C cables you mean to use. Look at the solder under U1101 and at the tails of the sockets.
2. Mount the board on the four front standoffs only and check that no pin touches the case. Then fit the three rear ones, which connect ground to the case.
3. Look at the marks in the six gap pads (`mech/ENCLOSURE.md`).

Then measure, on a bench supply with a current limit, in this order:

1. All rails and PG_BUF while the power is plugged in, pulled and lowered slowly, with and without a host. No current may flow into the host's VBUS.
2. CNV and ADC_SCK at the last converter, and the 104-bit frame with the three patterns of rule 13. The part for the logic inputs needs all channels switched on at 3.3 V. Settle `IFTIMING.RXDELAY` with it. Repeat the patterns cold and warm: the timing screen has little hold time left at the ends of the maker's threshold range (`DESIGN.md`, "Clocks and serial data"). Then the full data rate over USB, with both cable orientations.
3. Calibration (rule 16), all five steps, before any protection limit is tested: the rules for the battery resistance and for a wrong supply count on it. Begin with step 5, setpoint and voltage monitor. Use a fixture with its own current limit, and check its voltage and current with a meter.
4. One channel in ammeter mode with steps from 0.8 to 5 V and short outages at VIN, with the supply and the leads you mean to use. **Begin with a resistor as load that stands 10 V, not with a device under test.** Measure the supply without load first and state that voltage. Leave two seconds between steps; no supply that switches again and again, and VIN at the socket must not move by more than 0.15 V again and again ("Limits to know" in `DESIGN.md`). VOUT has to stay below 6 V; C247 and R284 are there for that. Supply, lead and contacts together need at least 20 mΩ and 15 mΩ more for every µH; ordinary test leads have that. A supply with remote sensing at the socket does not. Then state 1.8 V and connect 5 V: the channel has to refuse, with less than 2.1 V at VOUT. Repeat it with 1 Ω in series with a supply of 1.8 V, 0.8 V stated and a load pulse of 1 A: here up to 1.8 V may reach the load for some milliseconds, and the channel has to switch off. Unplug the supply and watch VIN fall. **Take the 1 Ω resistor out again** and state the right voltage. Then a load that pulses between 0 and 1 A at 500 Hz, half on and half off, from a supply with at most 0.1 Ω including its lead: VIN at the socket must stay within 0.15 V peak to peak. Record the current in R284 (the voltage over it) and the temperature of C247 for ten minutes, and stop if it rises by more than 10 K. Then a load that feeds back. Watch both inputs of U214, REV_N, AMM_G and the charge that returns. Then the same next to a channel that reads 200 nA.
5. Both battery resistance banks: real power in the resistors against the bound of rule 12, first with short pulses.
6. 200 nA, all range changes, 1.2 A peaks, and four channels at 1 A in the closed case. Take the temperature of Q201 and Q203, the shunts, the banks, the channel converters U203 and U403 and the comparators next to the banks. The heat model (tb26 in `sim/REPORT.md`) gives the figures to compare with. The converters come closest to their limit, the comparators set the highest room temperature.
7. Warm-up: load channel 1 alone with 5 V and 1 A for an hour. Read the isolated zeros of all channels every ten minutes, together with the thermometer of the MCU. Rule 17 rests on the model for this. Then switch 1 A on channel 2 on and off while channel 1 measures 200 nA: the reading may move by some nanoamperes.
