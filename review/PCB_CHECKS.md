# Board checks

State of the board on 2026-12-23, measured on the saved file `boards/quad_power_profiler/quad_power_profiler.kicad_pcb`. The constraints are those of section 6 in `ASTRA_REVIEW_4.md`. Distances between parts are pad centre to pad centre and are the same in all four channels, because the channel cells are exact copies.

## Rule checks

| Check | Result |
|---|---|
| KiCad DRC, all severities, with the fab's published limits as extra rules | 0 violations, 0 unconnected |
| Schematic parity | 0 differences |
| KiCad ERC, all severities | 0 |
| Netlist against the reviewed netlist (`plan/check_all.py`) | identical |
| Gerbers read back and compared with the schematic's nets | 783 nets, 0 shorts, 0 opens, 0 missing pads |
| Gerbers drawn with two independent readers and looked at | copper, mask, silkscreen, outline and drills as in KiCad |
| BOM against placement file | the same 1084 parts |

Smallest values used: track 0.15 mm, via 0.5 mm with 0.3 mm drill, silkscreen text 1.0 mm high with 0.15 mm strokes.

## Layout constraints

### 1. Force and sense

- The five shunt paths lie between two compact copper stars, VREG and VSNS. R201 and R202 of the sense amplifier and R294 and R296 of the reverse detector each have a pickup of their own at the stars.
- Voltage drop in copper at 1.25 A, copper at 60 °C, from a resistance calculation over the real copper shapes:

| Path | mV |
|---|---:|
| Buck output VBUCK | 2.4 |
| VREG | 5.8 |
| VSNS | 2.8 |
| VISO (output disconnect) | 4.5 |
| VOUT to socket / to header | 2.3 / 9.3 |
| VIN | 5.6 |

- With 1.25 A in all four channels, the grounds of the analog and converter ICs differ by at most 0.9 mV. They lie 0.7 to 1.6 mV below the ground of the sockets.

### 2. Precision input

- The input nets of the sense amplifier are 2.2 to 2.4 mm long. Within 1 mm of them run only VREG, REV_N, one gate line that is static while measuring, AMM_G and the amplifier's own feedback net. There is no VIN, +12VA, clock or switching copper.
- The input of the output-voltage buffer (U210 pin 10) is 2.4 mm from R249 and 2.3 mm from C228. SGND is 0.5 mm away and VTRK 0.9 mm.
- The inductor's switch node is more than 25 mm from U202 and U210.
- **Leakage at 200 nA cannot be proven on a drawing.** 1 GΩ from 5 V to a sense node would already be 5 nA. The procedure for the first boards is in `DESIGN.md`: clean, dry, then take the zero of range 1 at 0.8 V and at 5 V.

### 3. Current loops

- TPS54202: input capacitor 2.2 mm from pin 3 and pin 1, inductor 4.5 mm from pin 2.
- Gate drivers U206 and U207: supply capacitors 2.4 mm from pin 6.
- Every IC has a capacitor within 2.7 mm of its supply pin, with three exceptions: the comparators of the logic inputs (4.7 mm) and the MCU pins DECD (4.4 mm) and DECRF (3.2 mm, radio unused).
- Damping parts at every VIN: R284 lies 7.9 mm from the VIN socket, C247 4.5 mm from R284, in copper areas of their own. Six ground vias stand at C247 and eight VIN vias at R284. Same places in all four channels. R285, which empties C247, sits right beside R284 (1.3 mm between the bodies), 0.5 mm wide track to the VIN copper.
- D211, C240 and R290 of the event stretcher are 3.8, 2.5 and 4.6 mm from U204 pin 13.
- While this list was made, C1222 turned out to sit at the output of U1205 and not at the input of U1207, 15.7 mm away. It is now 2 mm from U1207 pin 1.

### 4. Power and heat

- VSYS at 2.47 A: at most 26.9 mV drop. The densest place carries 2.3 A per mm of width on the top layer, the fullest via 0.60 A. USB input: 9.1 mV.
- The pass FETs, the disconnect FETs and the resistor banks have copper of their own on their drain nets and vias to larger areas. Six gap pads lead the heat of the eight pass FETs Q201 to Q502 and of the two resistor banks into the case. The converters have no pad; the board spreads their heat.
- Distances from heat to precise parts: U202 to R222 (0.17 W at 5 V) 8.7 mm, to R254 13.5 mm, to Q202 15.4 mm. U801 to U1205 17 mm. The crystal to the channel 4 converter 10.6 mm. The MCU to the same converter 18 mm.
- R222 is the closest source of heat to U202. The estimate for the gradient there is 0.08 K/mm, about 1 µV across an input resistor. The limit for the whole input at 200 nA is 40 µV, and the zero calibration removes the steady part.

### 5. Simultaneous sampling, clocks and serial data

All numbers of this part come from `sim/tb/tb22_clock_edges.py`. The test reads the routed lines from the saved board, piece by piece, with the copper in the next layer (0.21 mm away) under each piece and one step per change of layer, and computes the edges at every input for a fast and a slow driver.

- **Lines.** ADC_SCK is 185 mm long, CNV 171 mm, RCLK 203 mm. They change layers 15, 15 and 13 times. 79 % of ADC_SCK and 84 % of CNV run next to ground copper, another 6 % and 5 % next to VSYS copper. The longest stretch with no copper in the next layer is 6.0 mm on ADC_SCK, 1.4 mm on CNV and 7.6 mm on RCLK, which switches only 200,000 times a second. Layer 2 is unbroken ground under all three. SDO4, the longest data line, has a stretch of 41 mm without copper in the next layer.
- **Edges.** Each of the three lines starts with resistor, 100 pF and resistor beside its buffer U1103. Every input then sees one clean edge: inside the threshold window of the inputs the voltage turns back by at most 42 mV (ADC_SCK), 34 mV (CNV) and 52 mV (RCLK). The edges pass the window in at most 9.6, 14.2 and 10.8 ns.
- **Same moment.** The convert pulse passes the threshold of the four converters within 1.5 ns if they are alike, and within 6.3 ns if their thresholds lie anywhere between 1.35 and 1.95 V.
- **Hold time.** Two neighbours in the data chain may have different thresholds, so the slow clock edge costs hold time. Seven resistors (R832 to R837, R966) at the data outputs delay each bit. What is left after the data-sheet limits, with every threshold between 1.35 and 1.95 V:

| Hop | Resistor | Hold time left, ns | Set-up time left, ns |
|---|---|---:|---:|
| U803 → U807 | R832, 2.2 kΩ | 4.4 | 9.6 |
| U807 → U809 | R833, 1.5 kΩ | 5.6 | 14.3 |
| U809 → U810 | R834, 1.5 kΩ | 6.0 | 16.1 |
| U810 → U802, half a clock later | R838, 47 Ω | 39.8 | 2.1 |
| U802 → U804 | R835, 2.7 kΩ | 4.4 | 12.3 |
| U804 → U813 | R836, 3.9 kΩ | 3.9 | 12.5 |
| U813 → U909 | R837, 3.3 kΩ | 4.7 | 10.3 |
| U909 → U910 | R966, 2.2 kΩ | 4.7 | 12.7 |
| U910 → MCU | R965, buffer U1104 | 0.66 | 7.8 |

  R838 sits at the driver of SDO4 and keeps this line from ringing. The data settle in 4.1 ns with it; without it the simulated line took 14.5 ns, more than there is time for.

  The band of 1.35 to 1.95 V is an assumption. The makers only state that 0.99 V is low and 2.31 V is high. With wider bands, for the clock and the data input of every chip, the same sums give (hold / set-up time left, ns):

| Hop | 1.15 to 2.15 V | 0.99 to 2.31 V |
|---|---:|---:|
| U803 → U807 | 1.2 / 7.6 | −1.5 / 5.9 |
| U807 → U809 | 1.4 / 12.0 | −1.9 / 10.0 |
| U809 → U810 | 0.8 / 13.3 | −2.1 / 10.9 |
| U810 → U802 | 37.3 / −1.7 | 34.9 / −3.9 |
| U802 → U804 | −0.5 / 9.8 | −3.5 / 7.5 |
| U804 → U813 | −0.3 / 9.2 | −3.6 / 7.0 |
| U813 → U909 | 0.7 / 7.2 | −2.7 / 5.0 |
| U909 → U910 | 0.2 / 10.2 | −3.4 / 8.0 |
| U910 → MCU | −0.2 / 5.3 | −1.6 / 3.9 |

  A negative figure means that a pair of chips at the opposite ends of that band would shift a bit. The margins are therefore conditional. The pattern test in rule 13 of `DESIGN.md` has to pass on every board, cold and warm.

  The last row needs `IFTIMING.RXDELAY = 3` in the MCU (rule 13 in `DESIGN.md`).
- Each converter's reference capacitor is 2.0 to 2.6 mm from its pin 1, the input filter 2.1 to 2.8 mm from pin 3. Layer 2 is one unbroken ground area under them.

### 6. MCU, ports and access

- Crystal: 3.3 and 4.8 mm from its pins. The antenna pin is open, with no track at it.
- USB data pair: 0.25 mm tracks, 0.15 mm gap over the ground layer, 91 Ω differential on the fab's standard 4-layer build (own field solution). D+ is 17.0 mm and D− 19.2 mm long, 13 ps apart. Both pass through the protector U1102, 2.5 mm from the connector.
- The power port J1201 has its own circuit. Its CC and data contacts go only to U1202.
- Labels on the board and on the case name every port, channel and pin, and the 15 V requirement.

### 7. Test points

- Eight pads per channel and twelve for the common part, 44 in all, on the top side and labelled. Three small ones per channel (TP205, TP207, TP208) have no room for a label.
- Printed references: 521 parts have one, the 17 connectors carry the names of their ports. 546 parts stand too close together for a legible reference: 328 resistors, 147 capacitors, 7 resistor arrays, 44 small transistors and diodes, 18 ICs, L1101 and one ferrite bead. The assembly drawing shows every part.

## Mechanical

- 238 × 135 mm, 1.6 mm, seven M3 holes. Under the four front bosses both outer layers are clear to 4.1 mm from the hole centre, so the standoffs there touch no copper even through a scratched mask. The three rear pads connect the case to ground. The nearest track is 4.3 mm from a hole centre.
- Fit in the case: no overlap of any of the 1158 bodies, see `mech/ENCLOSURE.md`.

## What only hardware can show

- Leakage and noise at 200 nA, and the neighbour channels while one switches ranges.
- Temperatures of the pass FETs, converters and resistor banks at full load in the closed case.
- Start of the crystal, USB High-Speed signal quality, and the timing of the 104-bit frame.
- Overload pulses of the ESR resistors against their pulse rating, and the pulse in R284 when a supply is plugged in (2 mJ).
- The voltage at VOUT when the supply steps or drops out, with the leads and the supply that will be used.
